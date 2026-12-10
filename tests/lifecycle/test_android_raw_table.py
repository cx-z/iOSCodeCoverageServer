"""Canonical raw tables preserve existing full lifecycle responsibilities."""

import unittest
import itertools
from unittest.mock import patch

from ioscoverage.storage import android_raw
from tests.lifecycle import test_android_independent_cleanup as independent
import tests.lifecycle.test_android_formal_delta as parent


class AndroidRawTableLifecycleTests(parent.AndroidFormalDeltaSharedTests):
    """Repeat real disk/Git validation with the new input policy and raw codec."""

    def setUp(self):
        """Set policy before any fixture input, fixed object or completion is hashed."""
        original = independent.AndroidIndependentCleanupTests.setUp
        def configured(fixture):
            fixture.raw_storage = getattr(self,'raw_storage',android_raw.FORMAT)
            return original(fixture)
        self.addCleanup(patch.stopall)
        patch.object(independent.AndroidIndependentCleanupTests,'setUp',configured).start()
        super().setUp()

    def test_expanded_formal_validates_new_raw_without_a_delta_decoder(self):
        """A mixed expanded formal reference still proves every compact raw field."""
        import copy
        import json
        from ioscoverage.analysis.android.publication import file_identity
        from ioscoverage.storage.android_formal_contract import FIXED_FORMAT,resolve
        from ioscoverage.storage.reports import CoverageReportError
        self.publisher.formal_format = FIXED_FORMAT
        directory,inputs = self.publisher.formal(self.f.new)
        resolve(self.store,inputs,full=False)
        path = self.f.new/'line-evidence.json'
        saved = path.read_bytes()
        damaged = json.loads(saved)
        damaged['lines'][-1]['state'] = 'uncovered'
        path.write_text(json.dumps(damaged))
        marker = self.f.new/'complete.json'
        complete = json.loads(marker.read_bytes())
        complete['outputs']['line-evidence.json'] = file_identity(path)
        marker.write_text(json.dumps(complete))
        changed = copy.deepcopy(inputs)
        changed['current_raw'].update(completion=file_identity(marker),export=file_identity(path))
        with self.assertRaises((ValueError,CoverageReportError)):resolve(self.store,changed,full=False)
        path.write_bytes(saved)


class AndroidRawPolicyCleanupTests(unittest.TestCase):
    """Policy/bytes agreement must gate both omission and offline deletion."""

    def fixture(self, independent_format=None, raw_storage=None):
        """Publish real immutable Run-set pairs; fake only the read-only DB snapshot."""
        fixture = independent.AndroidIndependentCleanupTests()
        fixture.independent_format,fixture.raw_storage = independent_format,raw_storage
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        return fixture

    def discovered(self, fixture):
        """Metadata discovery must not decode raw under either policy."""
        from ioscoverage.storage.reports import CoverageReportStore
        store = CoverageReportStore(fixture.paths.analysis_dir,None)
        with patch.object(android_raw,'load',side_effect=AssertionError('discovery decoded raw')):
            refs = store.get_mr_evidence_references(fixture.cycle,dict(coverage_engine='jacoco'))
        self.assertEqual(refs,fixture.refs())
        return refs

    def test_undeclared_table_blocks_selection_plan_apply_then_repairs(self):
        """Bound compact bytes cannot replace a keeper rejected by the complete reader."""
        import copy
        import hashlib
        import json
        from ioscoverage.analysis.android.publication import file_identity
        from ioscoverage.lifecycle.cleanup import RuntimeCleanupError
        from ioscoverage.lifecycle.secure_delete import SecureRuntimeDeletion
        from ioscoverage.storage.android_evidence import load
        from ioscoverage.storage.android_independent_contract import FORMAT
        from ioscoverage.storage.android_selection import metadata,selection,validate
        from ioscoverage.storage.reports import CoverageReportStore
        for independent_format,raw_version,missing_format in itertools.product((None,FORMAT),android_raw.FORMATS,(False,True)):
            if missing_format and raw_version == android_raw.FORMAT:
                continue
            with self.subTest(independent_format=independent_format,raw_version=raw_version,missing_format=missing_format):
                fixture = self.fixture(independent_format)
                root,cycle = fixture.paths.analysis_dir,fixture.cycle
                store = CoverageReportStore(root,None)
                # This must start from a real nonempty, usable replacement pair.
                for ref in self.discovered(fixture):load(store,cycle,ref)
                previous_plan = fixture.cleaner.run()
                self.assertEqual(len(previous_plan['candidates']),1)
                saved = {}
                for directory in (fixture.old,fixture.new):
                    path,marker = directory/'line-evidence.json',directory/'complete.json'
                    saved[path],saved[marker] = path.read_bytes(),marker.read_bytes()
                    raw = json.loads(saved[path])
                    raw.update(schema_version=1,coverage_engine='jacoco')
                    for row in raw['lines']:
                        for contributor in row['contributors']:
                            contributor.pop('module_id')
                            contributor.update(class_id='123',class_sha256='d'*64,
                                smap_sha256=hashlib.sha256(b'').hexdigest())
                        if row['covered']+row['missed'] == 0:row['contributors'] = []
                    inputs = json.loads((directory/'inputs.json').read_bytes())
                    self.assertNotIn('raw_storage',inputs)
                    # Rebind the entire physical output to isolate policy agreement.
                    path.unlink()
                    android_raw.write(path,dict(inputs,independent_format=FORMAT,
                        raw_storage=raw_version),raw)
                    if missing_format:
                        damaged = json.loads(path.read_bytes())
                        damaged.pop('format')
                        path.write_text(json.dumps(damaged))
                    complete = json.loads(saved[marker])
                    complete['outputs']['line-evidence.json'] = file_identity(path)
                    marker.write_text(json.dumps(complete))
                refs = self.discovered(fixture)
                for ref in refs:
                    with self.assertRaisesRegex(ValueError,'legacy raw coordinate' if missing_format else 'lack their input policy'):
                        load(store,cycle,ref)
                    with self.assertRaisesRegex(ValueError,'legacy raw coordinate' if missing_format else 'lack their input policy'):
                        validate(metadata(root,cycle,ref),root)
                proof = selection(root,cycle,refs)
                self.assertEqual(proof['references'],refs)
                self.assertFalse(proof['duplicates'])
                self.assertTrue(proof['retryable'])
                plan = fixture.cleaner.run()
                self.assertFalse(plan['candidates'])
                with patch.object(SecureRuntimeDeletion,'delete_tree',
                        side_effect=AssertionError('unproven deletion')):
                    result = fixture.cleaner.run(True,copy.deepcopy(plan))
                    self.assertEqual(result['released_bytes'],0)
                    with self.assertRaises(RuntimeCleanupError) as rejected:
                        fixture.cleaner.run(True,copy.deepcopy(previous_plan))
                self.assertEqual(rejected.exception.code,'android_plan_changed')
                self.assertTrue(fixture.old.exists() and fixture.new.exists())
                # Failure cannot poison a success proof or prevent a fresh repair.
                for path,data in saved.items():path.write_bytes(data)
                proof = selection(root,cycle,self.discovered(fixture))
                self.assertFalse(proof['retryable'])
                self.assertEqual(len(proof['duplicates']),1)
                repaired = fixture.cleaner.run()
                self.assertEqual(len(repaired['candidates']),1)
                self.assertGreater(fixture.cleaner.run(True,copy.deepcopy(repaired))['released_bytes'],0)
                self.assertFalse(fixture.old.exists())
                self.assertTrue(fixture.new.exists())

    def test_declared_table_remains_readable_and_nonempty_apply_is_allowed(self):
        """Correct policy preserves full readers, discovery and real isolated deletion."""
        import copy
        from ioscoverage.storage.android_evidence import load
        from ioscoverage.storage.android_independent_contract import FORMAT
        from ioscoverage.storage.android_selection import selection
        from ioscoverage.storage.reports import CoverageReportStore
        fixture = self.fixture(FORMAT,android_raw.FORMAT)
        refs = self.discovered(fixture)
        store = CoverageReportStore(fixture.paths.analysis_dir,None)
        before = [load(store,fixture.cycle,ref) for ref in refs]
        proof = selection(fixture.paths.analysis_dir,fixture.cycle,refs)
        self.assertFalse(proof['retryable'])
        self.assertEqual(len(proof['duplicates']),1)
        plan = fixture.cleaner.run()
        self.assertEqual(len(plan['candidates']),1)
        self.assertGreater(fixture.cleaner.run(True,copy.deepcopy(plan))['released_bytes'],0)
        self.assertFalse(fixture.old.exists())
        self.assertEqual(load(store,fixture.cycle,fixture.refs()[0]),before[0])

    def test_mismatched_compact_versions_block_candidate_keeper_and_apply(self):
        """Rebinding physical SHA/size cannot grant authority across raw policy versions."""
        import copy
        import json
        from ioscoverage.analysis.android.publication import file_identity
        from ioscoverage.lifecycle.cleanup import RuntimeCleanupError
        from ioscoverage.lifecycle.secure_delete import SecureRuntimeDeletion
        from ioscoverage.storage.android_evidence import load
        from ioscoverage.storage.android_independent_contract import FORMAT
        from ioscoverage.storage.android_selection import metadata,selection,validate
        from ioscoverage.storage.reports import CoverageReportStore
        for declared,other in itertools.permutations(android_raw.FORMATS,2):
            with self.subTest(declared=declared,physical=other):
                fixture=self.fixture(FORMAT,declared)
                root,cycle=fixture.paths.analysis_dir,fixture.cycle
                store=CoverageReportStore(root,None)
                prior=fixture.cleaner.run()
                self.assertEqual(len(prior['candidates']),1)
                saved={}
                for directory in (fixture.old,fixture.new):
                    path,marker=directory/'line-evidence.json',directory/'complete.json'
                    saved[path],saved[marker]=path.read_bytes(),marker.read_bytes()
                    inputs=json.loads((directory/'inputs.json').read_bytes())
                    raw=android_raw.load(path,inputs)
                    path.unlink();android_raw.write(path,dict(inputs,raw_storage=other),raw)
                    complete=json.loads(saved[marker]);complete['outputs']['line-evidence.json']=file_identity(path)
                    marker.write_text(json.dumps(complete))
                refs=self.discovered(fixture)
                for ref in refs:
                    with self.assertRaises(ValueError):load(store,cycle,ref)
                    with self.assertRaises(ValueError):validate(metadata(root,cycle,ref),root)
                proof=selection(root,cycle,refs)
                self.assertTrue(proof['retryable']);self.assertFalse(proof['duplicates'])
                plan=fixture.cleaner.run();self.assertFalse(plan['candidates'])
                with patch.object(SecureRuntimeDeletion,'delete_tree',side_effect=AssertionError('unproven deletion')):
                    self.assertEqual(fixture.cleaner.run(True,copy.deepcopy(plan))['released_bytes'],0)
                    with self.assertRaises(RuntimeCleanupError):fixture.cleaner.run(True,copy.deepcopy(prior))
                self.assertTrue(fixture.old.exists() and fixture.new.exists())
                for path,data in saved.items():path.write_bytes(data)
                plan=fixture.cleaner.run();self.assertEqual(len(plan['candidates']),1)
                self.assertGreater(fixture.cleaner.run(True,copy.deepcopy(plan))['released_bytes'],0)
                load(store,cycle,fixture.refs()[0])

    def test_missing_legacy_coordinate_roles_block_candidate_keeper_and_apply(self):
        """Removing policy, format AND references cannot authorize unreadable deletion."""
        import copy
        import hashlib
        import json
        from ioscoverage.analysis.android.publication import file_identity
        from ioscoverage.lifecycle.cleanup import RuntimeCleanupError
        from ioscoverage.lifecycle.secure_delete import SecureRuntimeDeletion
        from ioscoverage.storage.android_evidence import load
        from ioscoverage.storage.android_independent_contract import FORMAT
        from ioscoverage.storage.android_selection import metadata,selection,validate
        from ioscoverage.storage.reports import CoverageReportStore
        cases = ('neither','root_only','path_only','missing_line','mixed_last_row',
            'extension_control')
        for independent_format,case,version in itertools.product((None,FORMAT),cases,
                (android_raw.SOURCE_FORMAT,android_raw.CLASS_FORMAT,android_raw.OCCURRENCE_FORMAT)):
            with self.subTest(independent_format=independent_format,case=case,version=version):
                fixture=self.fixture(independent_format)
                root,cycle=fixture.paths.analysis_dir,fixture.cycle
                store=CoverageReportStore(root,None)
                previous=fixture.cleaner.run();self.assertEqual(len(previous['candidates']),1)
                originals={};control=case=='extension_control'
                for directory in (fixture.old,fixture.new):
                    path,marker=directory/'line-evidence.json',directory/'complete.json'
                    originals[path],originals[marker]=path.read_bytes(),marker.read_bytes()
                    raw=json.loads(originals[path]);coordinates=[{k:r[k] for k in
                        ('source_root_id','path','line')} for r in raw['lines']]
                    if control:
                        for row in raw['lines']:
                            row['source_index']={'kept':[None,True,1.0,'源码']}
                    else:
                        raw.update(schema_version=1,coverage_engine='jacoco')
                        for row in raw['lines']:
                            for c in row['contributors']:
                                c.pop('module_id');c.update(class_id='123',class_sha256='d'*64,
                                    smap_sha256=hashlib.sha256(b'').hexdigest())
                            if row['covered']+row['missed']==0:row['contributors']=[]
                        inputs=json.loads((directory/'inputs.json').read_bytes())
                        path.unlink();android_raw.write(path,dict(inputs,independent_format=FORMAT,
                            raw_storage=version),raw)
                        raw=json.loads(path.read_bytes());raw.pop('format')
                        if version==android_raw.OCCURRENCE_FORMAT:
                            # Remove every table and occurrence reference marker too;
                            # no coordinate proof may depend on recognising a format.
                            for key in ('classes','identities','sources'):raw.pop(key)
                            for row in raw['lines']:
                                row['contributors']=[dict(zip(android_raw.FACT_FIELDS,c[1:]))
                                    for c in row['contributors']]
                        for row,coordinate in zip(raw['lines'],coordinates):
                            row.pop('source_index')
                            if case in ('root_only','missing_line','mixed_last_row'):
                                row['source_root_id']=coordinate['source_root_id']
                            if case in ('path_only','missing_line','mixed_last_row'):
                                row['path']=coordinate['path']
                            if case=='missing_line':row.pop('line')
                        if case=='mixed_last_row':raw['lines'][-1].pop('path')
                    path.write_text(json.dumps(raw))
                    complete=json.loads(originals[marker]);complete['outputs']['line-evidence.json']=file_identity(path)
                    marker.write_text(json.dumps(complete))
                refs=self.discovered(fixture)
                for ref in refs:
                    if control:
                        value=load(store,cycle,ref)
                        self.assertTrue(value['payload']['lines'])
                        self.assertTrue(all(r['source_index']=={'kept':[None,True,1.0,'源码']}
                            for r in value['payload']['lines'].values()))
                        validate(metadata(root,cycle,ref),root)
                    else:
                        with self.assertRaisesRegex(ValueError,'legacy raw coordinate'):load(store,cycle,ref)
                        with self.assertRaisesRegex(ValueError,'legacy raw coordinate'):
                            validate(metadata(root,cycle,ref),root)
                proof=selection(root,cycle,refs)
                plan=fixture.cleaner.run()
                if control:
                    self.assertFalse(proof['retryable']);self.assertEqual(len(plan['candidates']),1)
                    self.assertGreater(fixture.cleaner.run(True,copy.deepcopy(plan))['released_bytes'],0)
                    load(store,cycle,fixture.refs()[0])
                    continue
                self.assertTrue(proof['retryable']);self.assertFalse(proof['duplicates'])
                self.assertFalse(plan['candidates']);self.assertEqual(proof['references'],refs)
                with patch.object(SecureRuntimeDeletion,'delete_tree',side_effect=AssertionError('unproven deletion')):
                    self.assertEqual(fixture.cleaner.run(True,copy.deepcopy(plan))['released_bytes'],0)
                    with self.assertRaises(RuntimeCleanupError) as rejected:
                        fixture.cleaner.run(True,copy.deepcopy(previous))
                self.assertEqual(rejected.exception.code,'android_plan_changed')
                self.assertTrue(fixture.old.exists() and fixture.new.exists())
                for path,data in originals.items():path.write_bytes(data)
                repaired=fixture.cleaner.run();self.assertEqual(len(repaired['candidates']),1)
                self.assertGreater(fixture.cleaner.run(True,copy.deepcopy(repaired))['released_bytes'],0)
                self.assertFalse(fixture.old.exists());load(store,cycle,fixture.refs()[0])
