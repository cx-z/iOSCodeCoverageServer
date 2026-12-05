"""The formal overlay is an exact history codec, never a generic patch."""

import copy
import hashlib
import unittest

from ioscoverage.analysis.android.publication import encoded
from ioscoverage.storage import android_formal_evidence as codec


class AndroidFormalEvidenceTests(unittest.TestCase):
    def setUp(self):
        """Retain multiple roots and contributor order, including a failed prefix."""
        self.owner = dict(build_id='old',git_sha='a'*40,input_sha='b'*64,completion_sha='c'*64)
        self.inputs = dict(formal_format=codec.FORMAT,history_policy='android-method-graph/3',
            current_raw=dict(export=dict(size=123,sha256='e'*64)),historical_evidence=[self.owner])
        self.raw = [dict(source_root_id=root,path='A.java',line=1,covered=2,missed=2,state='uncovered',
            contributors=[dict(class_name='A',method=method,original_line=1,covered=1,missed=1,
                class_id='12',class_sha256='f'*64,smap_sha256='') for method in ('a()I','b()I')])
            for root in ('main','embedded')]
        self.formal = copy.deepcopy(self.raw)
        for index,row in enumerate(self.formal):
            resolutions = []
            for contributor in row['contributors']:
                proof = dict(policy=self.inputs['history_policy'],proof='unchanged_method',
                    build_id=self.owner['build_id'],git_sha=self.owner['git_sha'],
                    input_set_sha256=self.owner['input_sha'],completion_sha256=self.owner['completion_sha'],
                    mapping_sha256='d'*64,source_root_id=row['source_root_id'],path=row['path'],
                    historical_line=2,historical_path='Before.java',class_name='A',method=contributor['method'])
                resolutions.append(dict(class_name='A',method=contributor['method'],resolution=proof))
            if index:
                resolutions[-1]['resolution'] = dict(policy=self.inputs['history_policy'],reason='no_applicable_compiler_proof')
            else:
                row.update(state='covered',historical_evidence=[r['resolution'] for r in resolutions])
            row['history_resolutions'] = resolutions

    def test_full_typed_roundtrip_and_old_canonical_logical_identity(self):
        """Positive inheritance and retained failures survive with every raw fact."""
        before = copy.deepcopy(self.raw)
        document = codec.encode(self.inputs,self.raw,self.formal)
        restored = codec.decode(document,self.inputs,self.raw)
        expected = dict(schema_version=1,coverage_engine='jacoco',lines=self.formal)
        self.assertEqual(encoded(restored),encoded(expected))
        data = encoded(expected)+b'\n'
        self.assertEqual(document['logical'],dict(size=len(data),sha256=hashlib.sha256(data).hexdigest()))
        self.assertEqual(self.raw,before)
        self.assertNotIn('contributors',str(document))
        self.assertEqual(len(document['changes']),2)

    def test_no_history_is_explicit_empty_changes_not_missing_or_null(self):
        """Unchanged whole Builds retain exact ordering, counters and types."""
        document = codec.encode(self.inputs,self.raw,self.raw)
        self.assertEqual(document['changes'],[])
        self.assertEqual(codec.decode(document,self.inputs,self.raw)['lines'],self.raw)
        for value in (None,[None],{},[dict(raw_line=True,history_resolutions=[])]):
            with self.subTest(value=value),self.assertRaises(ValueError):
                codec.validate(dict(document,changes=value),self.inputs,self.raw)
        del document['changes']
        with self.assertRaises(ValueError):codec.validate(document,self.inputs,self.raw)

    def test_unsupported_counter_type_order_coordinate_and_extra_differences_reject(self):
        """Do not silently drop unsupported facts, added/deleted rows or type changes."""
        cases = []
        for field,value in (('covered',True),('missed',2.0),('path','B.java'),('reason','extra')):
            rows = copy.deepcopy(self.formal);rows[0][field]=value;cases.append(rows)
        cases.extend((self.formal[::-1],self.formal[:1],self.formal+self.formal[:1]))
        for rows in cases:
            with self.subTest(rows=rows),self.assertRaises(ValueError):codec.encode(self.inputs,self.raw,rows)
        for rows in (self.raw+self.raw[:1],[dict(self.raw[0],line=True)],
                     [dict(self.raw[0],path='../A.java')],[dict(self.raw[0],history_resolutions=[])]):
            with self.assertRaises(ValueError):codec.encode(self.inputs,rows,rows)

    def test_strict_document_indices_and_logical_identity(self):
        """Reject all malformed indexes, roles, owners, versions and truncations."""
        good = codec.encode(self.inputs,self.raw,self.formal)
        cases = [dict(good,schema_version=True),dict(good,format='future'),dict(good,line_count=True),
            dict(good,line_count=3),dict(good,input_set_sha256='0'*64),dict(good,extra='role'),
            dict(good,logical=dict(size=True,sha256=good['logical']['sha256'])),
            dict(good,logical=dict(good['logical'],sha256='0'*64)),dict(good,changes=good['changes'][:1])]
        for index in (True,-1,2,'0',0.0,None):
            bad = copy.deepcopy(good);bad['changes'][0]['raw_line']=index;cases.append(bad)
        cases.extend((dict(good,changes=good['changes'][::-1]),
                      dict(good,changes=good['changes'][:1]*2)))
        for document in cases:
            with self.subTest(document=document),self.assertRaises(ValueError):codec.validate(document,self.inputs,self.raw)

    def test_history_order_failures_owner_and_decision_consistency(self):
        """A valid digest cannot excuse an invalid historical decision shape."""
        for field,value in (('source_root_id','other'),('path','B.java'),('class_name','Other'),
                ('method','other()I'),('build_id','other'),('completion_sha256','0'*64),
                ('mapping_sha256',False),('historical_line',True),('proof','unknown'),('policy','other')):
            rows = copy.deepcopy(self.formal);rows[0]['history_resolutions'][0]['resolution'][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):codec.encode(self.inputs,self.raw,rows)
        for change in ('reorder','missing','after_failure','reason','empty','covered_raw'):
            rows = copy.deepcopy(self.formal)
            if change=='reorder':rows[0]['history_resolutions'].reverse()
            elif change=='missing':rows[0]['history_resolutions'].pop()
            elif change=='after_failure':rows[1]['history_resolutions'].append(rows[1]['history_resolutions'][0])
            elif change=='reason':rows[1]['history_resolutions'][-1]['resolution']['reason']='discarded'
            elif change=='empty':rows[0]['history_resolutions']=[]
            else:self.raw[0]['state']='covered'
            with self.subTest(change=change),self.assertRaises(ValueError):codec.encode(self.inputs,self.raw,rows)
