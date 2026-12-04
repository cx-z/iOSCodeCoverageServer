"""Same-Build fixed objects preserve exact proofs and nonempty offline cleanup."""

import copy
import json
import unittest
from unittest.mock import patch

from ioscoverage.analysis.android.publication import file_identity,identity
from ioscoverage.storage.android_fixed_contract import FORMAT,REFERENCE,is_fixed_output,resolve,fixed_inputs
from ioscoverage.storage.android_formal_contract import FIXED_FORMAT,resolve as resolve_formal
from ioscoverage.storage.android_evidence import load
from ioscoverage.storage.android_selection import selection
from ioscoverage.storage.android_independent_contract import FORMAT as RAW,INTERMEDIATE_STORAGE,validate_outputs
from ioscoverage.storage.reports import CoverageReportStore,CoverageReportError
from ioscoverage.lifecycle.secure_delete import SecureRuntimeDeletion
from ioscoverage.lifecycle.cleanup import RuntimeCleanupError
from tests.lifecycle import test_android_independent_cleanup as independent
from tests.lifecycle import test_android_formal_raw_reference as formal


class AndroidSharedFixedTests(unittest.TestCase):
    """Keep real publisher/selector/cleaner, substituting only read-only DB inputs."""

    def setUp(self):
        """Publish two Run-sets sharing exactly one fixed object."""
        self.f = independent.AndroidIndependentCleanupTests()
        self.f.independent_format,self.f.intermediate_storage,self.f.fixed_storage = RAW,INTERMEDIATE_STORAGE,FORMAT
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.store = CoverageReportStore(self.f.paths.analysis_dir,None)
        self.inputs = json.loads((self.f.new/'inputs.json').read_bytes())
        self.fixed = resolve(self.store,self.f.new,self.inputs,self.store._load_json(self.f.new/'complete.json')['outputs'])
        self.publisher = formal.AndroidFormalRawReferenceTests()
        self.publisher.f,self.publisher.store,self.publisher.formal_format = self.f,self.store,FIXED_FORMAT

    def test_nonempty_selection_apply_keeps_shared_object_and_formal(self):
        """Full facts, raw SHA and local duties survive actual isolated deletion."""
        directory,_ = self.publisher.formal(self.f.new)
        before = self.store._load_state(self.f.cycle,self.publisher.state(directory))
        proof = selection(self.f.paths.analysis_dir,self.f.cycle,self.f.refs())
        self.assertEqual(len(proof['duplicates']),1)
        self.assertFalse(proof['retryable'])
        objects = list((self.f.paths.analysis_dir/'android-fixed').glob('*/*/*'))
        self.assertEqual(objects,[self.fixed['directory']])
        marker = file_identity(objects[0]/'complete.json')
        for d in (self.f.old,self.f.new,directory):
            outputs = self.store._load_json(d/'complete.json')['outputs']
            self.assertFalse(any(is_fixed_output(n) for n in outputs))
            self.assertIn('source-classification.json',outputs)
            self.assertIn('engine/merged.exec',outputs)
        for ref in self.f.refs():
            data = load(self.store,self.f.cycle,ref)
            self.assertEqual(len(data['payload']['lines']),3)
            self.assertEqual(data['export_sha256'],file_identity(self.f.new/'line-evidence.json')['sha256'])
        plan = self.f.cleaner.run()
        self.assertEqual(len(plan['candidates']),1)
        self.assertEqual(len(plan['fixed_dependencies']),1)
        self.f.cleaner.run(True,copy.deepcopy(plan))
        self.assertFalse(self.f.old.exists())
        self.assertEqual(file_identity(objects[0]/'complete.json'),marker)
        self.assertEqual(self.store._load_state(self.f.cycle,self.publisher.state(directory)),before)

    def test_all_external_role_damage_and_completion_replacement_reject(self):
        """No equal object or local detail excuses a broken bound role."""
        _,inputs = self.publisher.formal(self.f.new)
        for role in list(self.fixed['outputs'])+['complete.json','inputs.json']:
            path = self.fixed['directory']/role
            saved = path.read_bytes()
            for damage in ('missing','truncate','corrupt','symlink'):
                with self.subTest(role=role,damage=damage):
                    path.unlink()
                    if damage=='truncate':path.write_bytes(saved[:len(saved)//2])
                    elif damage=='corrupt':path.write_bytes(b'x'*len(saved))
                    elif damage=='symlink':path.symlink_to(self.f.new/'line-evidence.json')
                    with self.assertRaises((ValueError,CoverageReportError)):resolve_formal(self.store,inputs,full=False)
                    if damage=='symlink':
                        with self.assertRaises(RuntimeCleanupError):self.f.cleaner.run()
                    else:
                        self.assertFalse(self.f.cleaner.run()['candidates'])
                    if path.exists() or path.is_symlink():path.unlink()
                    path.write_bytes(saved)

    def test_undeclared_nested_completion_rejects_fixed_dependency(self):
        """A nested marker cannot bypass the exact completed object's inventory."""
        outputs = self.store._load_json(self.f.new/'complete.json')['outputs']
        for name in ('complete.json','unexpected.json'):
            with self.subTest(name=name):
                path = self.fixed['directory']/'engine'/name
                path.write_bytes(b'undeclared')
                try:
                    with self.assertRaises(CoverageReportError) as raised:
                        resolve(self.store,self.f.new,self.inputs,outputs)
                    self.assertEqual(raised.exception.code,'report_completion_invalid')
                finally:
                    path.unlink()
                resolve(self.store,self.f.new,self.inputs,outputs)

    def test_exact_fixed_identity_and_local_contract(self):
        """Runs alone do not change identity; fixed inputs and strict duties bind."""
        other = json.loads((self.f.old/'inputs.json').read_bytes())
        self.assertEqual(fixed_inputs(other),fixed_inputs(self.inputs))
        for field in ('build_id','cycle_id','manifest_sha256','engine','history_policy','structure_storage','git_sha'):
            changed = copy.deepcopy(self.inputs);changed[field]='different'
            self.assertNotEqual(identity(fixed_inputs(changed)),identity(fixed_inputs(self.inputs)))
        outputs = self.store._load_json(self.f.new/'complete.json')['outputs']
        validate_outputs(self.inputs,outputs)
        for name in self.fixed['outputs']:
            with self.assertRaises(ValueError):validate_outputs(self.inputs,{**outputs,name:{}})
        for missing in (REFERENCE,'line-evidence.json','source-classification.json','engine/merged.exec'):
            with self.assertRaises(ValueError):validate_outputs(self.inputs,{k:v for k,v in outputs.items() if k!=missing})
        with self.assertRaises(ValueError):validate_outputs(dict(self.inputs,fixed_storage='unknown'),outputs)
        path = self.f.new/REFERENCE
        ref = json.loads(path.read_bytes());ref['path']='../foreign';path.write_text(json.dumps(ref))
        with self.assertRaises(ValueError):resolve(self.store,self.f.new,self.inputs,{REFERENCE:file_identity(path)})

    def test_logical_mismatch_rejects_rebound_physical_completion(self):
        """Rebinding physical SHA cannot replace logical TSV identity."""
        descriptor = self.fixed['directory']/'engine/method-structure.tsv.storage.json'
        value = json.loads(descriptor.read_bytes());value['logical_sha256']='0'*64
        descriptor.write_text(json.dumps(value))
        marker = self.fixed['directory']/'complete.json'
        complete = json.loads(marker.read_bytes());complete['outputs']['engine/method-structure.tsv.storage.json']=file_identity(descriptor)
        marker.write_text(json.dumps(complete))
        path = self.f.new/REFERENCE
        ref = json.loads(path.read_bytes());ref['completion']=file_identity(marker);path.write_text(json.dumps(ref))
        with self.assertRaises(ValueError):resolve(self.store,self.f.new,self.inputs,{REFERENCE:file_identity(path)})

    def test_fixed_drift_after_isolation_preserves_quarantine(self):
        """External tree is a post-isolation prerequisite of the formal keeper."""
        self.publisher.formal(self.f.new)
        plan = self.f.cleaner.run();self.assertEqual(len(plan['candidates']),1)
        move = SecureRuntimeDeletion._move_to_quarantine
        def drift(secure,relative):
            """Damage shared bytes after the actual atomic rename."""
            name = move(secure,relative)
            (self.fixed['directory']/'engine/class-metadata.tsv').write_bytes(b'drift')
            return name
        with patch.object(SecureRuntimeDeletion,'_move_to_quarantine',drift):
            with self.assertRaises(RuntimeCleanupError):self.f.cleaner.run(True,plan)
        self.assertTrue(list(self.f.paths.analysis_dir.glob('.cleanup-quarantine-*/*/complete.json')))

    def test_history_current_previous_recovery_and_failed_dependencies(self):
        """Existing complete closure checks run against shared fixed dependencies."""
        for method in ('test_current_history_previous_and_cycle_only_recovery_are_protected',
                       'test_failed_attempt_retains_its_current_raw'):
            with self.subTest(method=method):getattr(self.publisher,method)()

    def test_different_build_tool_policy_and_fixed_content_never_borrow(self):
        """Distinct fixed identities publish distinct objects; same identity must match bytes."""
        from ioscoverage.storage.android_fixed_contract import object_directory
        marker = file_identity(self.fixed['directory']/'complete.json')
        for field,value in (('build_id','00000000-0000-0000-0000-000000000001'),
                            ('manifest_sha256','f'*64),('history_policy','next-graph-policy'),
                            ('engine',dict(self.inputs['engine'],helper_sha='e'*64))):
            inputs = dict(self.inputs,**{field:value})
            directory = self.f.publish(inputs)
            outputs = self.store._load_json(directory/'complete.json')['outputs']
            other = resolve(self.store,directory,inputs,outputs)
            self.assertNotEqual(other['directory'],self.fixed['directory'])
            self.assertEqual(other['directory'],object_directory(self.store,inputs))
        # A Run change alone selects the original object; different bytes must
        # fail publication rather than replace a completed object or its marker.
        inputs = dict(self.inputs,runs=self.inputs['runs'][:1]+[dict(self.inputs['runs'][0],id='00000000-0000-0000-0000-000000000002')])
        with self.assertRaises(ValueError):self.f.publish(inputs,{'engine/class-metadata.tsv':'different fixed bytes'})
        self.assertEqual(file_identity(self.fixed['directory']/'complete.json'),marker)
        self.assertFalse((self.f.paths.analysis_dir/'android-build'/self.f.cycle/self.f.build/identity(inputs)).exists())

    def test_old_local_results_and_shared_results_keep_separate_contracts(self):
        """Legacy plain/gzip/local duties cannot be silently interpreted as a reference."""
        from ioscoverage.storage.android_selection import metadata,replacement_reason
        old_inputs = dict(self.inputs)
        old_inputs.pop('fixed_storage');old_inputs.pop('structure_storage')
        local = self.f.publish(old_inputs)
        refs = self.f.refs()
        a = next(metadata(self.f.paths.analysis_dir,self.f.cycle,r) for r in refs if r['input_set_sha256']==local.name)
        b = next(metadata(self.f.paths.analysis_dir,self.f.cycle,r) for r in refs if r['input_set_sha256']==self.f.new.name)
        self.assertEqual(replacement_reason(a,b),'identity_or_policy_differs')
        graph = local/'engine/method-structure.tsv';graph.unlink()
        with self.assertRaises((ValueError,CoverageReportError)):
            load(self.store,self.f.cycle,next(r for r in refs if r['input_set_sha256']==local.name))
