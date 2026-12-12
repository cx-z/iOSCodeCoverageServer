"""Android independent cleanup with exact facts, provenance and quarantine failures."""

import copy
import base64
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import uuid
from unittest.mock import patch

from ioscoverage.analysis.android.publication import identity, write, publish, file_identity
from ioscoverage.analysis.android.source_classification import POLICY
from ioscoverage.lifecycle.android_independent_cleanup import AndroidIndependentCleaner
from ioscoverage.lifecycle.cleanup import RuntimeCleanupError
from ioscoverage.lifecycle.runtime_lock import RuntimeProcessLock
from ioscoverage.lifecycle.secure_delete import SecureRuntimeDeletion
from ioscoverage.runtime import RuntimePaths
from ioscoverage.storage.android_evidence import references, load
from ioscoverage.storage.android_selection import metadata, replacement_reason, selection
from ioscoverage.storage.reports import CoverageReportStore


class AndroidIndependentCleanupTests(unittest.TestCase):
    def setUp(self):
        """Publish tiny independent results; substitute only the read-only DB snapshot."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.paths = RuntimePaths.from_root(Path(temporary.name))
        self.paths.prepare_directories()
        self.cycle, self.build = str(uuid.uuid4()), str(uuid.uuid4())
        manifest = dict(schema_version=2,cycle_id=self.cycle,build_id=self.build,
            git_sha='a'*40,merge_base_sha='b'*40,target_sha_at_build='b'*40,
            platform='android',application_id='fixture',variant='debug',jacoco_version='0.8.16',artifacts={})
        directory = self.paths.data_dir/'cycles'/self.cycle/'builds'/self.build
        directory.mkdir(parents=True)
        write(directory/'manifest.json',manifest)
        self.inputs = dict(cycle_id=self.cycle,build_id=self.build,manifest_sha256=identity(manifest),
            engine=dict(jacoco_version='0.8.16',policy='fixture',jars={'helper':'a'*64}),
            git_sha='a'*40,merge_base_sha='b'*40,target_sha_at_build='b'*40,
            independent=True,historical_evidence=[],history_policy='android-method-graph/3')
        if getattr(self,'independent_format',None):
            self.inputs['independent_format'] = self.independent_format
        if getattr(self,'fixed_storage',None):
            from ioscoverage.analysis.android.structure_storage import FORMAT as GRAPH_FORMAT
            self.inputs.update(fixed_storage=self.fixed_storage,structure_storage=GRAPH_FORMAT)
        if getattr(self,'intermediate_storage',None):
            self.inputs['intermediate_storage'] = self.intermediate_storage
        if getattr(self,'raw_storage',None):
            self.inputs['raw_storage'] = self.raw_storage
        self.snapshot = dict(cycles=[dict(id=self.cycle)],builds=[dict(id=self.build,cycle_id=self.cycle,
            manifest_json=json.dumps(manifest),manifest_sha256=identity(manifest),
            platform='android',coverage_engine='jacoco',artifact_state='ready')],runs=[],states=[])
        for _ in range(2):
            rid = str(uuid.uuid4())
            meta = dict(schema_version=2,platform='android',cycle_id=self.cycle,build_id=self.build,
                application_id='fixture',variant='debug',jacoco_version='0.8.16')
            directory = self.paths.data_dir/'cycles'/self.cycle/'runs'/rid
            directory.mkdir(parents=True)
            write(directory/'metadata.json',meta)
            (directory/'payload.exec').write_bytes(b'original exec')
            desc = file_identity(directory/'payload.exec')
            (directory/'upload.sha256').write_text(desc['sha256'])
            self.snapshot['runs'].append(dict(id=rid,cycle_id=self.cycle,build_id=self.build,
                metadata_sha256=identity(meta),payload_size=desc['size'],payload_sha256=desc['sha256'],
                state='uploaded',analyzable=1,error_message=None))
        self.run_inputs = [{k:r[k] for k in ('id','cycle_id','build_id','metadata_sha256','payload_size','payload_sha256')}
                           for r in self.snapshot['runs']]
        # Find a deterministic input ordering with the superset BEFORE the old
        # consumer. This is a real hash, never an invented result directory name.
        for counter in range(1000):
            self.inputs['engine']['nonce'] = counter
            old = dict(self.inputs,runs=self.run_inputs[:1])
            new = dict(self.inputs,runs=self.run_inputs)
            if identity(new) < identity(old):
                break
        self.old = self.publish(old)
        self.new = self.publish(new)
        self.cleaner = AndroidIndependentCleaner(self.paths)
        self.addCleanup(patch.stopall)
        patch.object(self.cleaner.audit,'_snapshot',side_effect=lambda:copy.deepcopy(self.snapshot)).start()

    def publish(self, inputs, changes=None):
        """Use the production atomic/fsynced publisher, including all Build source facts."""
        staged = self.paths.analysis_dir/('fixture-'+uuid.uuid4().hex)
        staged.mkdir()
        rows = [dict(source_root_id='main',path='A.java',line=n,state=state,covered=covered,
            missed=missed,contributors=[dict(class_name='A',method='f()I',module_id=':app',
                original_line=n,covered=covered,missed=missed)])
            for n,state,covered,missed in ((1,'covered',2,0),(2,'uncovered',1,1),(3,'unknown',0,0))]
        source_text = 'class A { static int f() { return 0; } }\n// second\n// third\n'
        source_sha = hashlib.sha256(source_text.encode()).hexdigest()
        source = dict(source_root_id='main',module_id=':app',path='A.java',sha256=source_sha,archive_path='source')
        method = base64.b64encode(b'f()I').decode()
        graph = (f'M\tA\t{method}\t9\t\nI\tA\t{method}\t0\t1\tAAAAAw==\t0\n'
                 f'I\tA\t{method}\t1\t1\tAAAArA==\t1\nR\tA\t{method}\t0\t1\n'
                 f'R\tA\t{method}\t1\t1\nD\tA\t{method}\t1\t0\nE\tA\t{method}\t0\t1\tnormal\n')
        values = {'inputs.json':inputs,'summary.json':dict(completed_at='fixture'),
            'source-index.json':dict(roots=[dict(kind='main',source_root_id='main')],files=[source]),
            'class-index.json':dict(classes=[dict(name='A',class_id='123',sha256='d'*64,probe_count=2,
                source_status='bound',source_root_id='main',source_path='A.java',module_id=':app')]),
            'build-chain.json':dict(scope='fixture'),
            'source-classification.json':dict(schema_version=1,policy=POLICY,files=[]),
            'line-evidence.json':dict(lines=rows),'formal-line-evidence.json':dict(lines=rows),
            'cumulative-line-coverage.json':dict(input_set_sha256=identity(inputs)),
            'commands.json':dict(stage=str(staged)),
            'engine/class-metadata.tsv':'A\tQS5qYXZh\t\n',
            'engine/merged.exec':'merged fixture',
            'engine/method-lines.tsv':'legacy method counters',
            'engine/jacoco.xml':'legacy method XML',
            'engine/method-structure.tsv':graph,
            'source-snapshots/'+source_sha:source_text,
            'build-source-files/full.json':dict(source_text='fixed source',lines=rows)}
        if inputs.get('independent_format'):
            for name in ('formal-line-evidence.json','cumulative-line-coverage.json','build-source-files/full.json'):
                values.pop(name)
        if inputs.get('intermediate_storage'):
            for name in ('engine/method-lines.tsv','engine/jacoco.xml'):
                values.pop(name)
        from ioscoverage.storage.android_independent_contract import MERGED_EXEC,TRIMMED_INTERMEDIATE_STORAGE
        if inputs.get('intermediate_storage') == TRIMMED_INTERMEDIATE_STORAGE:
            values.pop(MERGED_EXEC)
        dependency = None
        if inputs.get('fixed_storage') and getattr(self,'reuse_graph',False):
            from ioscoverage.analysis.android.fixed_storage import lookup
            dependency = lookup(CoverageReportStore(self.paths.analysis_dir,None),inputs)
            if dependency is not None:
                values.pop('engine/method-structure.tsv')
        if inputs.get('raw_storage'):
            # Canonical normalize facts, rather than legacy permissive fixture fields.
            raw = values['line-evidence.json']
            raw.update(schema_version=1,coverage_engine='jacoco')
            for row in raw['lines']:
                for contributor in row['contributors']:
                    contributor.pop('module_id')
                    contributor.update(class_id='123',class_sha256='d'*64,smap_sha256=hashlib.sha256(b'').hexdigest())
                if row['covered']+row['missed'] == 0:
                    row['contributors'] = []
        values.update(changes or {})
        for name,value in values.items():
            path = staged/name
            path.parent.mkdir(parents=True,exist_ok=True)
            if isinstance(value,str):
                path.write_text(value)
            elif name == 'line-evidence.json' and inputs.get('raw_storage'):
                from ioscoverage.storage.android_raw import write as write_raw
                write_raw(path,inputs,value)
            else:
                write(path,value)
        if inputs.get('structure_storage') and dependency is None:
            from ioscoverage.analysis.android.structure_storage import compress
            compress(staged/'engine/method-structure.tsv')
        if inputs.get('fixed_storage'):
            from ioscoverage.analysis.android.fixed_storage import externalize
            externalize(CoverageReportStore(self.paths.analysis_dir,None),staged,inputs,external_graph=dependency)
        dest = self.paths.analysis_dir/'android-build'/inputs['cycle_id']/inputs['build_id']/identity(inputs)
        publish(staged,dest,'cycle_input_set_sha256',identity(inputs))
        return dest

    def refs(self):
        """Read the real production discovery order."""
        return references(self.paths.analysis_dir,self.cycle)

    def test_exact_superset_selection_and_whole_tree_deletion(self):
        """Every raw row/contributor and complete evidence identity survives selection."""
        store = CoverageReportStore(self.paths.analysis_dir,None)
        original = self.refs()
        discovered = store.get_mr_evidence_references(self.cycle,dict(coverage_engine='jacoco'))
        self.assertEqual(discovered,original)
        selected = selection(self.paths.analysis_dir,self.cycle,discovered)['references']
        consumed = store.get_mr_evidence(self.cycle,dict(coverage_engine='jacoco'),discovered)
        self.assertEqual(len(consumed),1)
        before = [load(store,self.cycle,r) for r in original]
        self.assertEqual(consumed,[before[0]])
        self.assertEqual(before[0]['payload'],before[1]['payload'])
        self.assertEqual(before[0]['export_sha256'],before[1]['export_sha256'])
        plan = self.cleaner.run()
        self.assertEqual(len(plan['candidates']),1)
        self.assertEqual(plan['candidates'][0]['relative'],str(self.old.relative_to(self.paths.root)))
        result = self.cleaner.run(True,json.loads(json.dumps(plan)))
        self.assertGreater(result['released_bytes'],0)
        self.assertFalse(self.old.exists())
        self.assertTrue(self.new.exists())
        self.assertEqual(self.refs(),selected)
        self.assertEqual(load(store,self.cycle,selected[0]),before[0])
        self.assertFalse(list(self.paths.analysis_dir.glob('.cleanup-quarantine-*')))
        self.assertEqual(len(self.cleaner.run()['candidates']),0)
        self.assertTrue(all((self.paths.data_dir/'cycles'/self.cycle/'runs'/r['id']/'payload.exec').exists()
                            for r in self.run_inputs))

    def test_identity_policy_runs_and_full_build_facts_are_not_interchangeable(self):
        """Reject same totals/different rows, root/module/class/SMAP/tool and Run drift."""
        refs = self.refs()
        old = metadata(self.paths.analysis_dir,self.cycle,refs[1])
        new = metadata(self.paths.analysis_dir,self.cycle,refs[0])
        self.assertIsNone(replacement_reason(old,new))
        for change in ('engine','history_policy','build_id','cycle_id','manifest_sha256','runs',
                       'line-evidence.json','source-index.json','engine/class-metadata.tsv',
                       'class-index.json','engine/method-structure.tsv','source-classification.json',
                       'build-source-files/full.json'):
            if change == 'build-source-files/full.json' and change not in new['completion']['outputs']:
                continue  # Raw-only contracts compare the retained source snapshot instead.
            changed = copy.deepcopy(new)
            if change in changed['inputs']:
                if change=='runs':
                    changed['inputs']['runs'][0]['payload_sha256'] = 'c'*64
                else:
                    changed['inputs'][change] = 'different'
            else:
                changed['completion']['outputs'][change]['sha256'] = 'c'*64
            self.assertIsNotNone(replacement_reason(old,changed),change)
        self.assertEqual(replacement_reason(new,old),'run_set_not_contained')

    def test_later_replacement_cannot_change_first_positive_provenance(self):
        """Equal facts do not authorize changing the first hit's full input/export SHA."""
        refs = self.refs()
        old = metadata(self.paths.analysis_dir,self.cycle,refs[1])
        new = metadata(self.paths.analysis_dir,self.cycle,refs[0])
        changed = copy.deepcopy(new)
        changed['reference']['input_set_sha256'] = 'f'*64
        self.assertEqual(replacement_reason(old,changed),'consumer_provenance_would_change')

    def test_missing_corrupt_or_symlink_replacement_never_filters_old(self):
        """Fall back to discovery on local proof failures; planner refuses unsafe bytes."""
        graph = self.new/'engine/method-structure.tsv'
        raw = graph.read_bytes()
        for failure in ('missing','corrupt','symlink'):
            with self.subTest(failure=failure):
                graph.unlink()
                if failure=='corrupt': graph.write_bytes(b'changed')
                if failure=='symlink': graph.symlink_to(self.old/'engine/method-structure.tsv')
                selected = selection(self.paths.analysis_dir,self.cycle,self.refs())
                self.assertEqual(len(selected['references']),2)
                if graph.exists() or graph.is_symlink(): graph.unlink()
                graph.write_bytes(raw)
        marker = self.new/'complete.json'
        original = marker.read_bytes()
        for field,value in (('outputs',[]),('schema_version',True)):
            changed = json.loads(original)
            changed[field] = value
            marker.write_text(json.dumps(changed))
            self.assertEqual(len(selection(self.paths.analysis_dir,self.cycle,self.refs())['references']),2)
            self.assertFalse(self.cleaner.run()['candidates'])
            marker.write_bytes(original)

    def test_plan_drift_lock_pending_and_recovery_prevent_deletion(self):
        """Review binds accurate trees and state; active readers require offline ownership."""
        plan = self.cleaner.run()
        with RuntimeProcessLock(self.paths.server_lock):
            with self.assertRaises(RuntimeCleanupError) as caught:
                self.cleaner.run(True,plan)
            self.assertEqual(caught.exception.code,'service_running')
        for status in ('queued','running'):
            self.snapshot['states'] = [dict(cycle_id=self.cycle,status=status)]
            self.assertFalse(self.cleaner.run()['candidates'])
        self.snapshot['states'] = []
        self.snapshot['runs'][0]['state'] = 'pending_build'
        self.assertFalse(self.cleaner.run()['candidates'])
        self.snapshot['runs'][0]['state'] = 'uploaded'
        (self.old/'unexpected').write_bytes(b'drift')
        with self.assertRaises(RuntimeCleanupError): self.cleaner.run(True,plan)
        self.assertTrue(self.old.exists())

    def test_quarantine_byte_change_preserves_unproven_tree(self):
        """A mutation after isolation must leave bytes in quarantine, never unlink them."""
        plan = self.cleaner.run()
        move = SecureRuntimeDeletion._move_to_quarantine
        def changed(secure,relative):
            name = move(secure,relative)
            (self.paths.analysis_dir/secure._quarantine_name/name/'unexpected').write_bytes(b'late change')
            return name
        with patch.object(SecureRuntimeDeletion,'_move_to_quarantine',changed):
            with self.assertRaises(RuntimeCleanupError): self.cleaner.run(True,plan)
        self.assertFalse(self.old.exists())
        self.assertTrue(list(self.paths.analysis_dir.glob('.cleanup-quarantine-*/candidate-*/unexpected')))
        self.assertTrue(self.new.exists())

    def test_keeper_drift_at_isolation_preserves_valid_candidate_in_quarantine(self):
        """A failed keeper check after isolation must not delete the last valid evidence."""
        store = CoverageReportStore(self.paths.analysis_dir,None)
        original_refs = self.refs()
        expected = load(store,self.cycle,original_refs[1])
        graph = self.new/'engine/method-structure.tsv'
        original_graph = graph.read_bytes()
        move = SecureRuntimeDeletion._move_to_quarantine
        for boundary in ('before_move','after_move'):
            for failure in ('bytes','missing','symlink'):
                plan = self.cleaner.run()
                self.assertEqual(len(plan['candidates']),1)
                candidate = plan['candidates'][0]
                self.assertEqual(candidate['relative'],str(self.old.relative_to(self.paths.root)))

                def damage_keeper():
                    """Change only the replacement after all public-path checks passed."""
                    if failure == 'bytes':
                        graph.write_bytes(b'X'*len(original_graph))
                    else:
                        graph.unlink()
                        if failure == 'symlink':
                            graph.symlink_to(self.old/'engine/method-structure.tsv')

                def isolate(secure,relative):
                    """Inject at either side of the real atomic candidate rename."""
                    if boundary == 'before_move':
                        damage_keeper()
                    name = move(secure,relative)
                    if boundary == 'after_move':
                        damage_keeper()
                    return name

                with patch.object(SecureRuntimeDeletion,'_move_to_quarantine',isolate):
                    with self.assertRaises(RuntimeCleanupError) as caught:
                        self.cleaner.run(True,plan)
                self.assertIn(caught.exception.code,('cleanup_candidate_identity_mismatch','cleanup_path_changed'))
                self.assertFalse(self.old.exists())
                quarantined = list(self.paths.analysis_dir.glob('.cleanup-quarantine-*/candidate-*'))
                self.assertEqual(len(quarantined),1)
                self.assertEqual([list(x) for x in self.cleaner.audit._directory_tree_identity(quarantined[0])],
                                 candidate['tree'])
                # Restore only this exact private fixture to prove the candidate
                # remains loadable, then reset it for the next injected boundary.
                parent = quarantined[0].parent
                quarantined[0].rename(self.old)
                parent.rmdir()
                self.assertEqual(load(store,self.cycle,original_refs[1]),expected)
                if graph.exists() or graph.is_symlink():
                    graph.unlink()
                graph.write_bytes(original_graph)

    def test_formal_history_and_current_recovery_dependencies_are_protected(self):
        """Even an older surviving formal binds exact input/completion and cannot be rewritten."""
        for historical in (True,False):
            with self.subTest(historical=historical):
                inputs = json.loads((self.old/'inputs.json').read_bytes())
                inputs['independent'] = False
                if historical:
                    inputs['historical_evidence'] = [dict(build_id=self.build,git_sha=inputs['git_sha'],
                        input_sha=self.old.name,completion_sha=file_identity(self.old/'complete.json')['sha256'])]
                staged = self.paths.analysis_dir/('formal-'+uuid.uuid4().hex)
                staged.mkdir()
                write(staged/'inputs.json',inputs)
                dest = self.paths.analysis_dir/'cycle-coverage'/self.cycle/self.build/identity(inputs)
                publish(staged,dest,'cycle_input_set_sha256',identity(inputs))
                plan = self.cleaner.run()
                self.assertFalse(plan['candidates'])
                retained = next(i for i in plan['retained'] if i['reference']['input_set_sha256']==self.old.name)
                self.assertIn('formal_history_completion' if historical else 'formal_current_or_recovery',retained['reasons'])

    def test_foreign_engine_and_original_input_drift_are_retained(self):
        """Android cannot enable LLVM compaction; any unproven original blocks its pair."""
        self.snapshot['builds'][0]['platform'] = 'ios'
        self.assertFalse(self.cleaner.run()['candidates'])
        self.snapshot['builds'][0]['platform'] = 'android'
        path = self.paths.data_dir/'cycles'/self.cycle/'runs'/self.run_inputs[0]['id']/'payload.exec'
        path.write_bytes(b'changed original')
        self.assertFalse(self.cleaner.run()['candidates'])

    def test_audit_plan_is_atomic_private_and_never_overwrites_review(self):
        """An interrupted audit publication cannot replace the reviewed deletion authority."""
        from ioscoverage.cli.cleanup_runtime_data import _write_plan
        path = self.paths.root.parent/('review-'+uuid.uuid4().hex+'.json')
        self.addCleanup(lambda:path.unlink(missing_ok=True))
        plan = self.cleaner.run()
        with patch('ioscoverage.cli.cleanup_runtime_data.os.fsync',side_effect=OSError('injected')):
            with self.assertRaises(OSError): _write_plan(path,plan)
        self.assertFalse(path.exists())
        _write_plan(path,plan)
        self.assertEqual(path.stat().st_mode & 0o777,0o600)
        self.assertEqual(json.loads(path.read_bytes()),plan)
        with self.assertRaises(FileExistsError): _write_plan(path,dict(changed=True))
        self.assertEqual(json.loads(path.read_bytes()),plan)

    def test_future_mr_heads_keep_full_source_and_evidence_identity_after_cleanup(self):
        """Compare every projected field on edits, shifts and restored future Git heads."""
        from tests.analysis.test_android_history import AndroidHistoryTests
        harness = AndroidHistoryTests()
        harness.setUp()
        self.addCleanup(harness.doCleanups)
        entry, diff = harness.java_evidence()
        original_refs = self.refs()
        selected = selection(self.paths.analysis_dir,self.cycle,original_refs)['references']
        def project(refs, head):
            evidence = []
            for ref in refs:
                item = copy.deepcopy(entry)
                item['input_set_sha256'] = ref['input_set_sha256']
                item['export_sha256'] = json.loads((self.new/'complete.json').read_bytes())['outputs']['line-evidence.json']['sha256']
                evidence.append(item)
            return harness.f.projector.project(harness.f.cycle,dict(diff,head_sha=head),evidence,
                dict(build_id=entry['build_id'],details={}))
        original_source = harness.f.repository.source(diff['head_sha'],'Model.java')
        heads = [diff['head_sha'],harness.f.commit({'Model.java':'\n'+original_source}),
                 harness.f.commit({'Model.java':original_source.replace('return 1','return 3')}),
                 harness.f.commit({'Model.java':original_source})]
        expected = [project(original_refs,head) for head in heads]
        self.cleaner.run(True,self.cleaner.run())
        self.assertEqual([project(self.refs(),head) for head in heads],expected)
        self.assertEqual(self.refs(),selected)

    def test_post_cleanup_dispatch_same_build_late_old_build_and_no_current_build(self):
        """Real Android orchestration still dispatches each Build; helper work is stubbed."""
        from ioscoverage.analysis.android.analyzer import AndroidCycleAnalyzer
        from ioscoverage.analysis.orchestrator import CycleAnalysisOrchestrationError
        from types import SimpleNamespace
        self.cleaner.run(True,self.cleaner.run())
        before = file_identity(self.new/'complete.json')
        events = []
        analyzer = AndroidCycleAnalyzer(SimpleNamespace(analysis_root=self.paths.analysis_dir/'single-build',
            database_path=self.paths.database))
        first = dict(self.snapshot['builds'][0],git_sha='a'*40,created_at='1',
            manifest_json=json.dumps(dict(variant='debug',application_id='fixture',process_scope='main',
                scope_policy='all',jacoco_version='0.8.16')))
        old = dict(first,id=str(uuid.uuid4()),git_sha='b'*40,created_at='0')
        runs = [dict(r) for r in self.snapshot['runs']]
        late = dict(runs[0],id=str(uuid.uuid4()),build_id=old['id'])
        snapshot = dict(cycle=dict(id=self.cycle,head_sha='a'*40),builds=[old,first],runs=runs+[late])
        def analyze(snap,historical=(),independent=False):
            events.append((snap['builds'][0]['id'] if independent else 'formal',independent,
                           [r['id'] for r in snap['runs']],len(historical)))
            return SimpleNamespace(output_directory=self.new,orchestration_input_sha256=self.new.name)
        with patch('ioscoverage.analysis.android.toolchain.load',return_value=(None,None,{})), \
                patch.object(analyzer,'_analyze',side_effect=analyze):
            analyzer.analyze(snapshot)
            self.assertEqual([e[1] for e in events],[True,True,False])
            self.assertIn(late['id'],events[0][2])
            snapshot['cycle']['head_sha'] = 'c'*40
            events.clear()
            with self.assertRaises(CycleAnalysisOrchestrationError): analyzer.analyze(snapshot)
            self.assertEqual([e[1] for e in events],[True,True])
        self.assertEqual(file_identity(self.new/'complete.json'),before)

    def test_cleanup_retains_legacy_and_gzip_graphs_for_real_future_history(self):
        """Decode retained graphs and execute inherit() after deleting a whole independent."""
        from ioscoverage.analysis.android.history import inherit
        from ioscoverage.analysis.android.structure_storage import FORMAT
        from ioscoverage.analysis.android.structure import methods
        for compressed in (False,True):
            if compressed:
                base = dict(self.inputs,structure_storage=FORMAT)
                for nonce in range(1000):
                    base['engine'] = dict(self.inputs['engine'],codec_nonce=nonce)
                    old, new = dict(base,runs=self.run_inputs[:1]), dict(base,runs=self.run_inputs)
                    if identity(new) < identity(old): break
                old_dir, retained = self.publish(old), self.publish(new)
            else:
                old_dir, retained = self.old,self.new
            plan = self.cleaner.run()
            self.cleaner.run(True,plan)
            self.assertFalse(old_dir.exists())
            raw = json.loads((retained/'line-evidence.json').read_bytes())['lines'][:1]
            missed = copy.deepcopy(raw)
            missed[0].update(state='uncovered',covered=0,missed=2)
            missed[0]['contributors'][0].update(covered=0,missed=2)
            index = json.loads((retained/'source-index.json').read_bytes())
            bundle = {name:(retained/name).read_bytes() for name in ('source-index.json','class-index.json')}
            bundle['source'] = (retained/'source-snapshots'/index['files'][0]['sha256']).read_bytes()
            entry = dict(directory=retained,build_id=self.build,git_sha=self.inputs['git_sha'],
                input_sha=retained.name,completion_sha=file_identity(retained/'complete.json')['sha256'])
            text = (retained/'engine/class-metadata.tsv').read_text()
            result = inherit(bundle,missed,retained/'engine/method-structure.tsv',[entry],text)
            self.assertEqual(result[0]['state'],'covered')
            self.assertEqual((result[0]['covered'],result[0]['missed']),(0,2))
            self.assertEqual(result[0]['historical_evidence'][0]['completion_sha256'],entry['completion_sha'])
            self.assertTrue(methods(retained/'engine/method-structure.tsv'))
