"""Formal raw references preserve report identities and offline dependency closure."""

import copy
import json
import shutil
import unittest
import uuid
from unittest.mock import patch

from ioscoverage.analysis.android.build_sources import publish_sources
from ioscoverage.analysis.android.publication import identity,write,publish,file_identity,reference
from ioscoverage.storage.android_formal_contract import FORMAT,current_inputs,resolve
from ioscoverage.storage.android_independent_contract import FORMAT as RAW_FORMAT
from ioscoverage.storage.reports import CoverageReportStore,CoverageReportError
from ioscoverage.lifecycle.cleanup import RuntimeCleanupError
from ioscoverage.lifecycle.secure_delete import SecureRuntimeDeletion
from tests.lifecycle import test_android_independent_cleanup as fixture


class AndroidFormalRawReferenceTests(unittest.TestCase):
    def setUp(self):
        """Use real raw completions and original-input binding in an isolated root."""
        self.f = fixture.AndroidIndependentCleanupTests()
        self.f.independent_format = RAW_FORMAT
        self.f.intermediate_storage = getattr(self,'intermediate_storage',None)
        self.f.fixed_storage = getattr(self,'fixed_storage',None)
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.store = CoverageReportStore(self.f.paths.analysis_dir,None)

    def formal(self, raw, historical=(), *, source_projection=None):
        """Publish full formal duties with an explicit external raw completion."""
        inputs = json.loads((raw/'inputs.json').read_bytes())
        inputs.update(independent=False,historical_evidence=list(historical),formal_format=getattr(self,'formal_format',FORMAT),
            current_raw=dict(build_id=self.f.build,input_set_sha256=raw.name,
                completion=file_identity(raw/'complete.json'),export=file_identity(raw/'line-evidence.json')))
        if source_projection is not None:
            inputs['source_projection'] = source_projection
        staged = self.f.paths.analysis_dir/('formal-fixture-'+uuid.uuid4().hex)
        staged.mkdir()
        for path in raw.rglob('*'):
            if getattr(self,'formal_format',FORMAT) != FORMAT:
                from ioscoverage.storage.android_formal_contract import is_fixed_output
                if is_fixed_output(path.relative_to(raw).as_posix()):
                    continue
            if path.is_file() and path.name not in ('inputs.json','summary.json','commands.json','line-evidence.json','complete.json','fixed-reference.json'):
                target = staged/path.relative_to(raw)
                target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(path,target)
        sha = identity(inputs)
        counts = dict(changed_new_side=3,measurable=2,covered=1,uncovered=1,unknown=1,
            not_measurable=0,deleted_excluded=0,covered_with_inherited_evidence=0)
        from ioscoverage.storage.android_raw import load as load_raw
        rows = load_raw(raw/'line-evidence.json',inputs,expected=inputs['current_raw']['export'])['lines']
        source_files = []
        if source_projection is not None:
            fixed = resolve(self.store, inputs)['fixed_directory']
            index = (fixed/'source-index.json').read_bytes()
            bundle = {'source-index.json': index}
            for source in json.loads(index)['files']:
                bundle[source['archive_path']] = (fixed/'source-snapshots'/source['sha256']).read_bytes()
            source_files = publish_sources(staged, bundle, rows, inputs=inputs)
        outputs = {'inputs.json':inputs,'commands.json':[],
            'formal-line-evidence.json':dict(lines=rows),
            'cumulative-line-coverage.json':dict(lines=[dict(row,repo_relative_path=row['path'],
                new_line_number=row['line'],reason='fixture',regions=[],instruction_evidence=row) for row in rows]),
            'summary.json':dict(status='complete',coverage_engine='jacoco',cycle_id=self.f.cycle,
                current_build_id=self.f.build,cycle_input_set_sha256=sha,completed_at='2026-01-01T00:00:00Z',
                lines=counts,per_file=[dict(repo_relative_path='A.java',git_status='A',**counts)],
                changed_line_coverage_percent=50,build_source_files=source_files)}
        from ioscoverage.storage.android_formal_evidence import FORMATS as DELTA_FORMATS,OUTPUT,LEGACY_OUTPUT,encode
        if inputs['formal_format'] in DELTA_FORMATS:
            outputs.pop(LEGACY_OUTPUT)
            outputs[OUTPUT] = encode(inputs,rows,rows)
        for name,value in outputs.items():write(staged/name,value)
        dest = self.f.paths.analysis_dir/'cycle-coverage'/self.f.cycle/self.f.build/sha
        publish(staged,dest,'cycle_input_set_sha256',sha)
        stage = self.f.paths.analysis_dir/('orchestration-fixture-'+uuid.uuid4().hex)
        stage.mkdir()
        write(stage/'manifest.json',dict(coverage_engine='jacoco',inputs=inputs))
        write(stage/'summary.json',dict(cycle_id=self.f.cycle,current_build_id=self.f.build,
            orchestration_input_sha256=sha,cycle_input_set_sha256=sha,completed_at='2026-01-01T00:00:00Z'))
        write(stage/'results.json',dict(cycle_coverage_result=reference(dest,'cycle_input_set_sha256',sha)))
        publish(stage,self.f.paths.analysis_dir/'cycle-latest'/self.f.cycle/sha,'orchestration_input_sha256',sha)
        return dest,inputs

    def state(self, directory):
        """Bind reader state to one immutable formal success."""
        return dict(latest_success_generation=1,latest_success_orchestration_sha256=directory.name,
            latest_success_cycle_input_sha256=directory.name,latest_success_current_build_id=self.f.build)

    def test_exact_reference_read_and_nonrecursive_recovery_identity(self):
        """Fallback reports the complete external raw SHA and its actual input owner."""
        directory,inputs = self.formal(self.f.old)
        self.assertEqual(identity(current_inputs(inputs)),self.f.old.name)
        self.assertEqual(resolve(self.store,inputs)['inputs'],json.loads((self.f.old/'inputs.json').read_bytes()))
        report = self.store._load_state(self.f.cycle,self.state(directory))
        self.assertEqual(report['android_evidence']['evidence_identity'],dict(
            input_set_sha256=self.f.old.name,export_sha256=file_identity(self.f.old/'line-evidence.json')['sha256']))
        self.assertEqual(report['android_evidence']['source_bindings']['A.java'],dict(source_root_id='main',module_id=':app'))
        self.assertFalse((directory/'line-evidence.json').exists())
        plan = self.f.cleaner.run()
        self.assertFalse(plan['candidates'])
        retained = next(x for x in plan['retained'] if x['reference']['input_set_sha256']==self.f.old.name)
        self.assertIn('formal_current_or_recovery',retained['reasons'])
        self.assertNotIn('formal_dependency_unproven',retained['reasons'])

    def test_referenced_keeper_allows_nonempty_offline_apply(self):
        """A supported new contract must permit real proof and isolated cleanup."""
        directory,_ = self.formal(self.f.new)
        original = self.store._load_state(self.f.cycle,self.state(directory))
        plan = self.f.cleaner.run()
        self.assertEqual(len(plan['candidates']),1)
        self.assertEqual(plan['candidates'][0]['reference']['input_set_sha256'],self.f.old.name)
        self.f.cleaner.run(True,copy.deepcopy(plan))
        self.assertTrue(self.f.new.is_dir())
        self.assertFalse(self.f.old.exists())
        self.assertEqual(self.store._load_state(self.f.cycle,self.state(directory)),original)

    def test_current_history_previous_and_cycle_only_recovery_are_protected(self):
        """All surviving formal generations close direct and indirect raw dependencies."""
        _,old_inputs = self.formal(self.f.old)
        history = dict(build_id=self.f.build,git_sha=old_inputs['git_sha'],input_sha=self.f.old.name,
            completion_sha=file_identity(self.f.old/'complete.json')['sha256'])
        current,_ = self.formal(self.f.new,[history])
        shutil.rmtree(self.f.paths.analysis_dir/'cycle-latest'/self.f.cycle/current.name)
        plan = self.f.cleaner.run()
        self.assertFalse(plan['candidates'])
        reasons = {x['reference']['input_set_sha256']:x['reasons'] for x in plan['retained']}
        self.assertIn('formal_history_completion',reasons[self.f.old.name])
        self.assertIn('formal_current_or_recovery',reasons[self.f.new.name])
        self.assertNotIn('formal_dependency_unproven',reasons[self.f.new.name])

    def test_exact_run_tool_build_completion_and_export_binding(self):
        """Foreign raw or equal totals cannot satisfy the exact input/reference."""
        _,inputs = self.formal(self.f.old)
        for field in ('build','runs','engine','completion','export','input','format','missing_format'):
            bad = copy.deepcopy(inputs)
            if field=='build':bad['current_raw']['build_id']=str(uuid.uuid4())
            elif field=='runs':bad['runs']=json.loads((self.f.new/'inputs.json').read_bytes())['runs']
            elif field=='engine':bad['engine']['policy']='other'
            elif field=='completion':bad['current_raw']['completion']['sha256']='0'*64
            elif field=='export':bad['current_raw']['export']['sha256']='0'*64
            elif field=='input':bad['current_raw']['input_set_sha256']=self.f.new.name
            elif field=='format':bad['formal_format']='unknown'
            else:bad.pop('formal_format')
            with self.subTest(field=field),self.assertRaises((ValueError,CoverageReportError)):
                resolve(self.store,bad)

    def test_bound_raw_damage_rejects_formal_without_rewriting_completion(self):
        """Published dependencies are mandatory; exact restoration re-enables reads."""
        directory,_ = self.formal(self.f.old)
        marker = file_identity(directory/'complete.json')
        for name in ('line-evidence.json','complete.json','inputs.json'):
            path = self.f.old/name
            saved = path.read_bytes()
            for damage in ('missing','truncate','corrupt'):
                with self.subTest(name=name,damage=damage):
                    path.unlink()
                    if damage=='truncate':path.write_bytes(saved[:len(saved)//2])
                    elif damage=='corrupt':path.write_bytes(b'x'*len(saved))
                    with self.assertRaises(CoverageReportError):
                        self.store._load_state(self.f.cycle,self.state(directory))
                    self.assertFalse(self.f.cleaner.run()['candidates'])
                    self.assertEqual(file_identity(directory/'complete.json'),marker)
                    if path.exists():path.unlink()
                    path.write_bytes(saved)
            self.store._load_state(self.f.cycle,self.state(directory))

    def test_failed_attempt_retains_its_current_raw(self):
        """Unpublished derivations retain the raw identity needed for diagnosis."""
        inputs = json.loads((self.f.old/'inputs.json').read_bytes())
        inputs.update(independent=False,formal_format=getattr(self,'formal_format',FORMAT),current_raw=dict(build_id=self.f.build,
            input_set_sha256=self.f.old.name,completion=file_identity(self.f.old/'complete.json'),
            export=file_identity(self.f.old/'line-evidence.json')))
        failed = self.f.paths.analysis_dir/'.failed/attempt'
        failed.mkdir(parents=True)
        write(failed/'inputs.json',inputs)
        plan = self.f.cleaner.run()
        self.assertFalse(plan['candidates'])
        self.assertIn('failed_attempt_current_raw',next(x for x in plan['retained']
            if x['reference']['input_set_sha256']==self.f.old.name)['reasons'])

    def test_formal_keeper_drift_preserves_quarantined_candidate(self):
        """Offline reproof includes the formal's keeper again after isolation."""
        directory,_ = self.formal(self.f.new)
        marker = file_identity(directory/'complete.json')
        plan = self.f.cleaner.run()
        self.assertEqual(len(plan['candidates']),1)
        move = SecureRuntimeDeletion._move_to_quarantine
        def drift(secure,relative):
            """Damage only this isolated fixture after the candidate has moved."""
            name = move(secure,relative)
            (self.f.new/'line-evidence.json').write_bytes(b'keeper drift')
            return name
        with patch.object(SecureRuntimeDeletion,'_move_to_quarantine',drift):
            with self.assertRaises(RuntimeCleanupError):self.f.cleaner.run(True,plan)
        self.assertTrue(list(self.f.paths.analysis_dir.glob('.cleanup-quarantine-*/*/complete.json')))
        self.assertEqual(file_identity(directory/'complete.json'),marker)

    def test_mixed_legacy_and_referenced_formal_plain_and_gzip_closure(self):
        """Mixed contracts remain real consumers with closed independent identities."""
        from ioscoverage.analysis.android.structure_storage import FORMAT as GRAPH_FORMAT
        legacy_inputs = json.loads((self.f.old/'inputs.json').read_bytes())
        legacy_inputs.pop('independent_format')
        legacy = self.f.publish(legacy_inputs)
        staged = self.f.paths.analysis_dir/'legacy-formal-fixture'
        staged.mkdir()
        legacy_formal = dict(legacy_inputs,independent=False)
        write(staged/'inputs.json',legacy_formal)
        publish(staged,self.f.paths.analysis_dir/'cycle-coverage'/self.f.cycle/self.f.build/identity(legacy_formal),
            'cycle_input_set_sha256',identity(legacy_formal))
        raw_inputs = dict(json.loads((self.f.new/'inputs.json').read_bytes()),structure_storage=GRAPH_FORMAT)
        packed = self.f.publish(raw_inputs)
        directory,_ = self.formal(packed,[dict(build_id=self.f.build,git_sha=legacy_inputs['git_sha'],
            input_sha=legacy.name,completion_sha=file_identity(legacy/'complete.json')['sha256'])])
        self.store._load_state(self.f.cycle,self.state(directory))
        plan = self.f.cleaner.run()
        self.assertEqual(len(plan['candidates']),1)
        reasons = {x['reference']['input_set_sha256']:x['reasons'] for x in plan['retained']}
        self.assertIn('formal_history_completion',reasons[legacy.name])
        self.assertIn('formal_current_or_recovery',reasons[packed.name])
        self.assertTrue(all('formal_dependency_unproven' not in r for r in reasons.values()))
