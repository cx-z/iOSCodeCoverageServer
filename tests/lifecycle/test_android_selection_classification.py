"""Offline omission requires source-bound classification, not just equal bytes."""

import copy
import json
import unittest
from unittest.mock import patch

from ioscoverage.analysis.android.publication import file_identity
from ioscoverage.analysis.android.source_classification import POLICY
from ioscoverage.lifecycle.cleanup import RuntimeCleanupError
from ioscoverage.lifecycle.secure_delete import SecureRuntimeDeletion
from ioscoverage.storage import android_raw
from ioscoverage.storage.android_evidence import load
from ioscoverage.storage.android_independent_contract import FORMAT
from ioscoverage.storage.android_selection import metadata,selection,validate
from ioscoverage.storage.reports import CoverageReportStore
from tests.lifecycle import test_android_raw_table as parent


class AndroidSelectionClassificationTests(unittest.TestCase):
    """Exercise the reader, selection and real private plan/apply with rebound sidecars."""

    fixture = parent.AndroidRawPolicyCleanupTests.fixture
    discovered = parent.AndroidRawPolicyCleanupTests.discovered

    def test_bad_binding_candidate_keeper_and_equal_pair_block_then_repair(self):
        """Equal descriptors cannot authorize deletion of facts the reader rejects."""
        for version in (None,*android_raw.FORMATS):
            for owner in ('candidate','keeper','pair'):
                for damage in ('source','module'):
                    with self.subTest(version=version,owner=owner,damage=damage):
                        f=self.fixture(FORMAT,version)
                        root,cycle=f.paths.analysis_dir,f.cycle
                        store=CoverageReportStore(root,None)
                        prior=f.cleaner.run();self.assertEqual(len(prior['candidates']),1)
                        directories=(f.old,f.new) if owner=='pair' else (f.old if owner=='candidate' else f.new,)
                        saved={}
                        for directory in directories:
                            path,marker=directory/'source-classification.json',directory/'complete.json'
                            saved[path],saved[marker]=path.read_bytes(),marker.read_bytes()
                            source=json.loads((directory/'source-index.json').read_bytes())['files'][0]
                            entry=dict(source_root_id=source['source_root_id'],path=source['path'],
                                module_id=source['module_id'],source_sha256=source['sha256'],lines={})
                            entry['source_sha256' if damage=='source' else 'module_id']='f'*64 if damage=='source' else ':foreign'
                            path.write_text(json.dumps(dict(schema_version=1,policy=POLICY,files=[entry])))
                            complete=json.loads(saved[marker]);complete['outputs'][path.name]=file_identity(path)
                            marker.write_text(json.dumps(complete))
                        refs=self.discovered(f)
                        for ref in refs:
                            if root/'android-build'/cycle/ref['build_id']/ref['input_set_sha256'] in directories:
                                with self.assertRaisesRegex(ValueError,'source classification binding differs'):
                                    load(store,cycle,ref)
                                with self.assertRaisesRegex(ValueError,'source classification binding differs'):
                                    validate(metadata(root,cycle,ref),root)
                        proof=selection(root,cycle,refs)
                        self.assertEqual(proof['references'],refs);self.assertFalse(proof['duplicates'])
                        if owner=='pair':self.assertTrue(proof['retryable'])
                        plan=f.cleaner.run();self.assertFalse(plan['candidates'])
                        with patch.object(SecureRuntimeDeletion,'delete_tree',side_effect=AssertionError('unproven deletion')):
                            self.assertEqual(f.cleaner.run(True,copy.deepcopy(plan))['released_bytes'],0)
                            with self.assertRaises(RuntimeCleanupError) as rejected:
                                f.cleaner.run(True,copy.deepcopy(prior))
                        self.assertEqual(rejected.exception.code,'android_plan_changed')
                        self.assertTrue(f.old.exists() and f.new.exists())
                        for path,data in saved.items():path.write_bytes(data)
                        repaired=f.cleaner.run();self.assertEqual(len(repaired['candidates']),1)
                        self.assertGreater(f.cleaner.run(True,copy.deepcopy(repaired))['released_bytes'],0)
                        load(store,cycle,f.refs()[0])

    def test_local_external_and_legacy_classification_controls(self):
        """Keep supported v1 ignore behavior and validate v2 against resolved fixed sources."""
        from ioscoverage.storage.android_fixed_contract import FORMAT as FIXED
        from tests.lifecycle import test_android_independent_cleanup as independent
        for fixed in (False,True):
            for policy in (POLICY,'android-source-classification/1'):
                with self.subTest(fixed=fixed,policy=policy):
                    f=independent.AndroidIndependentCleanupTests()
                    f.independent_format=FORMAT;f.raw_storage=android_raw.OCCURRENCE_FORMAT
                    if fixed:f.fixed_storage=FIXED
                    f.setUp();self.addCleanup(f.doCleanups)
                    root,cycle=f.paths.analysis_dir,f.cycle
                    for directory in (f.old,f.new):
                        item=metadata(root,cycle,next(r for r in f.refs() if r['input_set_sha256']==directory.name))
                        source=json.loads((item['fixed']['directory']/'source-index.json').read_bytes())['files'][0]
                        path,marker=directory/'source-classification.json',directory/'complete.json'
                        value=dict(schema_version=1,policy=policy,files=[dict(source_root_id=source['source_root_id'],
                            path=source['path'],module_id=source['module_id'],source_sha256=source['sha256'],lines={})])
                        if policy=='android-source-classification/1':
                            # Reader compatibility intentionally ignores v1 decisions.
                            value['files'][0].update(source_sha256='f'*64,module_id=':legacy')
                        path.write_text(json.dumps(value));complete=json.loads(marker.read_bytes())
                        complete['outputs'][path.name]=file_identity(path);marker.write_text(json.dumps(complete))
                    refs=self.discovered(f)
                    for ref in refs:
                        validate(metadata(root,cycle,ref),root);load(CoverageReportStore(root,None),cycle,ref)
                    self.assertEqual(len(selection(root,cycle,refs)['duplicates']),1)
                    if policy==POLICY:
                        saved={}
                        for directory in (f.old,f.new):
                            path,marker=directory/'source-classification.json',directory/'complete.json'
                            saved[path],saved[marker]=path.read_bytes(),marker.read_bytes()
                            value=json.loads(saved[path]);value['files'][0]['source_sha256']='f'*64
                            path.write_text(json.dumps(value));complete=json.loads(saved[marker])
                            complete['outputs'][path.name]=file_identity(path);marker.write_text(json.dumps(complete))
                        for ref in self.discovered(f):
                            with self.assertRaisesRegex(ValueError,'source classification binding differs'):
                                validate(metadata(root,cycle,ref),root)
                        self.assertFalse(f.cleaner.run()['candidates'])
                        for path,data in saved.items():path.write_bytes(data)
                    plan=f.cleaner.run();self.assertEqual(len(plan['candidates']),1)
                    self.assertGreater(f.cleaner.run(True,copy.deepcopy(plan))['released_bytes'],0)
