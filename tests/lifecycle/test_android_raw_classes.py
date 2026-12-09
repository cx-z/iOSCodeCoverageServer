"""Class-table policy retains complete lifecycle responsibilities."""

import unittest

from ioscoverage.storage import android_raw
from tests.lifecycle import test_android_raw_table as parent
from tests.lifecycle import test_android_formal_history_recovery as recovery
from tests.lifecycle import test_android_independent_cleanup as independent
from unittest.mock import patch


class AndroidRawClassLifecycleTests(parent.AndroidRawTableLifecycleTests):
    """Repeat real disk/Git/consumer proofs under the class-table policy."""

    raw_storage = android_raw.CLASS_FORMAT


class AndroidRawClassCleanupTests(unittest.TestCase):
    """Rebound physical exports cannot hide a damaged candidate or keeper."""

    fixture = parent.AndroidRawPolicyCleanupTests.fixture
    discovered = parent.AndroidRawPolicyCleanupTests.discovered

    def test_each_class_role_candidate_keeper_plan_apply_repair(self):
        """Prove real nonempty plans, reject stale plans, then retry from repaired bytes."""
        import copy
        import json
        from unittest.mock import patch
        from ioscoverage.analysis.android.publication import file_identity
        from ioscoverage.lifecycle.cleanup import RuntimeCleanupError
        from ioscoverage.lifecycle.secure_delete import SecureRuntimeDeletion
        from ioscoverage.storage.android_evidence import load
        from ioscoverage.storage.android_independent_contract import FORMAT
        from ioscoverage.storage.android_selection import metadata,selection,validate
        from ioscoverage.storage.reports import CoverageReportStore
        cases=('bool','float','negative','range','class_binding','mixed_role',
            'duplicate_class','unused_class','missing_format','all_markers_removed')
        for owner in ('candidate','keeper'):
            for case in cases:
                with self.subTest(owner=owner,case=case):
                    f=self.fixture(FORMAT,android_raw.CLASS_FORMAT)
                    root,cycle=f.paths.analysis_dir,f.cycle
                    store=CoverageReportStore(root,None)
                    prior=f.cleaner.run();self.assertEqual(len(prior['candidates']),1)
                    # The original fixture's old tree is the deletion candidate.
                    directory=f.old if owner=='candidate' else f.new
                    path,marker=directory/'line-evidence.json',directory/'complete.json'
                    saved,completion=path.read_bytes(),marker.read_bytes()
                    doc=json.loads(saved)
                    if case in ('bool','float','negative','range'):
                        doc['identities'][-1]['class_index']={'bool':True,'float':0.0,
                            'negative':-1,'range':len(doc['classes'])}[case]
                    elif case=='class_binding':doc['classes'][-1]['class_sha256']='f'*64
                    elif case=='mixed_role':doc['identities'][-1]['class_id']='inline'
                    elif case=='duplicate_class':doc['classes'].append(dict(doc['classes'][0]))
                    elif case=='unused_class':doc['classes'].append(dict(doc['classes'][0],class_id='unused'))
                    else:
                        # No-policy fixture identities are rehashed through a fresh fixture
                        # in the shared cross-policy suite. Here explicit policy is kept:
                        # missing physical version or all roles must still reject.
                        doc.pop('format')
                        if case=='all_markers_removed':
                            for row in doc['lines']:
                                row.pop('source_index')
                                for c in row['contributors']:c.pop('identity')
                            for v in doc['identities']:v.pop('class_index')
                            for key in ('classes','identities','sources'):doc.pop(key)
                    path.write_text(json.dumps(doc))
                    complete=json.loads(completion)
                    complete['outputs']['line-evidence.json']=file_identity(path)
                    marker.write_text(json.dumps(complete))
                    refs=self.discovered(f)
                    ref=next(r for r in refs if r['input_set_sha256']==directory.name)
                    with self.assertRaises(ValueError):load(store,cycle,ref,line_coordinates=frozenset())
                    with self.assertRaises(ValueError):validate(metadata(root,cycle,ref),root)
                    proof=selection(root,cycle,refs)
                    # Unequal physical facts already forbid replacement; explicit
                    # candidate/keeper validate above separately proves codec rejection.
                    self.assertEqual(proof['references'],refs);self.assertFalse(proof['duplicates'])
                    plan=f.cleaner.run();self.assertFalse(plan['candidates'])
                    with patch.object(SecureRuntimeDeletion,'delete_tree',side_effect=AssertionError('unproven deletion')):
                        self.assertEqual(f.cleaner.run(True,copy.deepcopy(plan))['released_bytes'],0)
                        with self.assertRaises(RuntimeCleanupError):f.cleaner.run(True,copy.deepcopy(prior))
                    self.assertTrue(f.old.exists() and f.new.exists())
                    path.write_bytes(saved);marker.write_bytes(completion)
                    repaired=f.cleaner.run();self.assertEqual(len(repaired['candidates']),1)
                    self.assertGreater(f.cleaner.run(True,copy.deepcopy(repaired))['released_bytes'],0)
                    load(store,cycle,f.refs()[0])

    def test_declared_class_pair_has_nonempty_apply(self):
        """A valid class table authorizes the same stateless isolated replacement proof."""
        import copy
        from ioscoverage.storage.android_independent_contract import FORMAT
        f=self.fixture(FORMAT,android_raw.CLASS_FORMAT)
        self.discovered(f)
        plan=f.cleaner.run();self.assertEqual(len(plan['candidates']),1)
        self.assertGreater(f.cleaner.run(True,copy.deepcopy(plan))['released_bytes'],0)


class AndroidRawClassRecoveryTests(recovery.AndroidFormalHistoryRecoveryTests):
    """Real _finish recovery must reprove every class-table historical dependency."""

    def setUp(self):
        """Select the new policy before any fixture input or completion is hashed."""
        original=independent.AndroidIndependentCleanupTests.setUp
        def configured(fixture):
            fixture.raw_storage=android_raw.CLASS_FORMAT
            return original(fixture)
        self.addCleanup(patch.stopall)
        patch.object(independent.AndroidIndependentCleanupTests,'setUp',configured).start()
