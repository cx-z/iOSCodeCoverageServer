"""Canonical raw tables preserve existing full lifecycle responsibilities."""

import unittest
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
            fixture.raw_storage = android_raw.FORMAT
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
        for independent_format in (None,FORMAT):
            with self.subTest(independent_format=independent_format):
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
                        raw_storage=android_raw.FORMAT),raw)
                    complete = json.loads(saved[marker])
                    complete['outputs']['line-evidence.json'] = file_identity(path)
                    marker.write_text(json.dumps(complete))
                refs = self.discovered(fixture)
                for ref in refs:
                    with self.assertRaisesRegex(ValueError,'lack their input policy'):
                        load(store,cycle,ref)
                    with self.assertRaisesRegex(ValueError,'lack their input policy'):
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
