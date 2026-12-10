"""Occurrence-table policy retains complete lifecycle responsibilities."""

import unittest

from ioscoverage.storage import android_raw
from tests.lifecycle import test_android_raw_table as parent
from tests.lifecycle import test_android_formal_history_recovery as recovery
from tests.lifecycle import test_android_independent_cleanup as independent
from unittest.mock import patch


class AndroidRawOccurrenceLifecycleTests(parent.AndroidRawTableLifecycleTests):
    """Repeat real disk/Git/consumer proofs under the occurrence-array policy."""

    raw_storage = android_raw.OCCURRENCE_FORMAT


class AndroidRawOccurrenceCleanupTests(unittest.TestCase):
    """Rebound physical exports cannot hide a damaged candidate or keeper."""

    fixture = parent.AndroidRawPolicyCleanupTests.fixture
    discovered = parent.AndroidRawPolicyCleanupTests.discovered

    def test_each_occurrence_role_candidate_keeper_plan_apply_repair(self):
        """Reject at the intended slot/proof gate, including identical damaged exports."""
        import copy
        import json
        from ioscoverage.analysis.android.publication import file_identity
        from ioscoverage.lifecycle.cleanup import RuntimeCleanupError
        from ioscoverage.lifecycle.secure_delete import SecureRuntimeDeletion
        from ioscoverage.storage.android_evidence import load
        from ioscoverage.storage.android_independent_contract import FORMAT
        from ioscoverage.storage.android_selection import metadata,selection,validate
        from ioscoverage.storage.reports import CoverageReportStore
        bad_values={'bool':True,'float':0.5,'negative':-1,'null':None,'string':'1'}
        cases=tuple((position,kind) for position in range(4) for kind in bad_values)+(
            'range','class_binding','mixed_role','duplicate_class','unused_class',
            'missing_format','all_markers_removed','length','object_role',
            'fact_swap','position_swap','contribution_swap')
        logical_cases=('fact_swap','position_swap','contribution_swap')
        for owner in ('candidate','keeper','pair'):
            for case in cases:
                with self.subTest(owner=owner,case=case):
                    f=self.fixture(FORMAT,android_raw.OCCURRENCE_FORMAT)
                    root,cycle=f.paths.analysis_dir,f.cycle
                    store=CoverageReportStore(root,None)
                    if case in logical_cases:
                        # Establish two valid same-identity occurrences with distinct
                        # original lines/counters BEFORE issuing a nonempty plan.
                        for directory in (f.old,f.new):
                            path,marker=directory/'line-evidence.json',directory/'complete.json'
                            inputs=json.loads((directory/'inputs.json').read_bytes())
                            raw=android_raw.load(path,inputs)
                            row=raw['lines'][1];c=row['contributors'][0]
                            row['contributors']=[dict(c,covered=1,missed=0),
                                dict(c,original_line=c['original_line']+1,covered=0,missed=1)]
                            path.unlink();android_raw.write(path,inputs,raw)
                            complete=json.loads(marker.read_bytes())
                            complete['outputs'][path.name]=file_identity(path)
                            marker.write_text(json.dumps(complete))
                    prior=f.cleaner.run();self.assertEqual(len(prior['candidates']),1)
                    directories=(f.old,f.new) if owner=='pair' else (f.old if owner=='candidate' else f.new,)
                    saved={}
                    for directory in directories:
                        path,marker=directory/'line-evidence.json',directory/'complete.json'
                        saved[path],saved[marker]=path.read_bytes(),marker.read_bytes()
                        doc=json.loads(saved[path])
                        if isinstance(case,tuple):
                            position,kind=case
                            doc['lines'][0]['contributors'][0][position]=bad_values[kind]
                            error='invalid Android contributor '+('index' if position==0 else 'facts')
                        elif case=='range':
                            doc['lines'][0]['contributors'][0][0]=len(doc['identities'])
                            error='invalid Android contributor index'
                        elif case=='class_binding':
                            doc['classes'][-1]['class_sha256']='f'*64;error='logical evidence differs'
                        elif case=='mixed_role':
                            doc['identities'][-1]['class_id']='inline';error='class reference role'
                        elif case=='duplicate_class':
                            doc['classes'].append(dict(doc['classes'][0]));error='duplicate Android raw class identity'
                        elif case=='unused_class':
                            doc['classes'].append(dict(doc['classes'][0],class_id='unused'));error='unused Android raw class identity'
                        elif case=='length':
                            doc['lines'][0]['contributors'][0].append(0);error='occurrence role'
                        elif case=='object_role':
                            c=doc['lines'][0]['contributors'][0]
                            doc['lines'][0]['contributors'][0]=dict(zip(('identity','original_line','covered','missed'),c))
                            error='occurrence role'
                        elif case in logical_cases:
                            cs=doc['lines'][1]['contributors']
                            totals=tuple(sum(c[i] for c in cs) for i in (2,3))
                            if case=='fact_swap':cs[0][2:],cs[1][2:]=cs[1][2:],cs[0][2:]
                            elif case=='position_swap':cs[0][1],cs[1][1]=cs[1][1],cs[0][1]
                            else:cs.reverse()
                            self.assertEqual(tuple(sum(c[i] for c in cs) for i in (2,3)),totals)
                            self.assertEqual([c[0] for c in cs],[0,0])
                            self.assertTrue(all(type(v) is int and v>=0 for c in cs for v in c))
                            self.assertTrue(all(c[1]>0 and c[2]+c[3]>0 for c in cs))
                            error='Android raw logical evidence differs'
                        else:
                            doc.pop('format');error='raw table contract'
                            if case=='all_markers_removed':
                                for row in doc['lines']:
                                    row.pop('source_index')
                                    for c in row['contributors']:c.pop(0)
                                for v in doc['identities']:v.pop('class_index')
                                for key in ('classes','identities','sources'):doc.pop(key)
                        path.write_text(json.dumps(doc))
                        complete=json.loads(saved[marker]);complete['outputs'][path.name]=file_identity(path)
                        marker.write_text(json.dumps(complete))
                    refs=self.discovered(f)
                    for ref in refs:
                        if root/'android-build'/cycle/ref['build_id']/ref['input_set_sha256'] in directories:
                            with self.assertRaisesRegex(ValueError,error):load(store,cycle,ref,line_coordinates=frozenset())
                            with self.assertRaisesRegex(ValueError,error):validate(metadata(root,cycle,ref),root)
                    proof=selection(root,cycle,refs)
                    self.assertEqual(proof['references'],refs);self.assertFalse(proof['duplicates'])
                    # The paired case has equal physical descriptors, so selection
                    # must reach validation instead of declining unequal facts.
                    if owner=='pair':self.assertTrue(proof['retryable'])
                    plan=f.cleaner.run();self.assertFalse(plan['candidates'])
                    with patch.object(SecureRuntimeDeletion,'delete_tree',side_effect=AssertionError('unproven deletion')):
                        self.assertEqual(f.cleaner.run(True,copy.deepcopy(plan))['released_bytes'],0)
                        with self.assertRaises(RuntimeCleanupError):f.cleaner.run(True,copy.deepcopy(prior))
                    self.assertTrue(f.old.exists() and f.new.exists())
                    for path,data in saved.items():path.write_bytes(data)
                    repaired=f.cleaner.run();self.assertEqual(len(repaired['candidates']),1)
                    self.assertGreater(f.cleaner.run(True,copy.deepcopy(repaired))['released_bytes'],0)
                    load(store,cycle,f.refs()[0])

    def test_declared_occurrence_pair_has_nonempty_apply(self):
        """Valid occurrence arrays authorize the same stateless isolated replacement proof."""
        import copy
        from ioscoverage.storage.android_independent_contract import FORMAT
        f=self.fixture(FORMAT,android_raw.OCCURRENCE_FORMAT)
        self.discovered(f)
        plan=f.cleaner.run();self.assertEqual(len(plan['candidates']),1)
        self.assertGreater(f.cleaner.run(True,copy.deepcopy(plan))['released_bytes'],0)


class AndroidRawOccurrenceRecoveryTests(recovery.AndroidFormalHistoryRecoveryTests):
    """Real _finish recovery must reprove every occurrence-array historical dependency."""

    def setUp(self):
        """Select the new policy before any fixture input or completion is hashed."""
        original=independent.AndroidIndependentCleanupTests.setUp
        def configured(fixture):
            fixture.raw_storage=android_raw.OCCURRENCE_FORMAT
            return original(fixture)
        self.addCleanup(patch.stopall)
        patch.object(independent.AndroidIndependentCleanupTests,'setUp',configured).start()
