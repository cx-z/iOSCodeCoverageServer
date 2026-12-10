"""Complete ordered raw round trips and strict local-table failure boundaries."""

import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ioscoverage.storage import android_raw as codec
from ioscoverage.analysis.android.publication import encoded,file_identity


class AndroidRawCodecTests(unittest.TestCase):
    """Exercise actual on-disk bytes, full logical proofs and independent inputs."""

    def setUp(self):
        """Use full current contributor identities and diverse preserved JSON values."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)/'raw.json'
        self.inputs = dict(independent_format='android-independent-raw/1',raw_storage=getattr(self,'raw_storage',codec.FORMAT))
        c = dict(class_name='p/A',class_id='123',class_sha256='a'*64,method='f()V',
            smap_sha256='b'*64,original_line=7,covered=0,missed=2)
        self.raw = dict(schema_version=1,coverage_engine='jacoco',instrumentation_exclusions=['X'],
            external_classes=['external'],extension={'null':None,'bool':True,'int':1,'float':1.0,'unicode':'源码'},
            lines=[dict(source_root_id='main',path='A.java',line=3,state='uncovered',covered=1,missed=4,
                source={'reason':['kept',None]},contributors=[dict(c),dict(c,original_line=8,covered=1),
                    dict(c,class_id='456'),dict(c,class_sha256='c'*64),dict(c,smap_sha256='d'*64)]),
                dict(source_root_id='embedded',path='B.java',line=1,state='covered',covered=2,missed=0,
                    contributors=[dict(c,covered=2,missed=0)]),
                dict(source_root_id='main',path='A.java',line=99,state='unknown',covered=0,missed=0,contributors=[])])

    def document(self):
        """Produce actual compact JSON with the exclusive staged writer."""
        codec.write(self.path,self.inputs,self.raw)
        return json.loads(self.path.read_bytes())

    def test_full_fields_types_order_and_deterministic_bytes(self):
        """Equal names never alias differing class/SMAP identities or occurrences."""
        doc = self.document()
        self.assertEqual(len(doc['identities']),4)
        self.assertEqual([c[0] if isinstance(c,list) else c['identity'] for c in doc['lines'][0]['contributors']],[0,0,1,2,3])
        restored = codec.load(self.path,self.inputs,expected=file_identity(self.path))
        self.assertEqual(encoded(restored),encoded(self.raw))
        self.assertEqual(doc['logical'],dict(size=len(encoded(self.raw)+b'\n'),
            sha256=__import__('hashlib').sha256(encoded(self.raw)+b'\n').hexdigest()))
        other = self.path.with_name('again.json');codec.write(other,self.inputs,self.raw)
        self.assertEqual(other.read_bytes(),self.path.read_bytes())
        restored['lines'][0]['contributors'][0]['class_name'] = 'mutated'
        self.assertEqual(restored['lines'][0]['contributors'][1]['class_name'],'p/A')
        self.assertEqual(codec.load(self.path,self.inputs)['lines'][0]['contributors'][0]['class_name'],'p/A')

    def test_zero_partial_complete_and_unique_identities(self):
        """Zero hits, partial red, complete green and empty evidence retain their facts."""
        for rows in ([],self.raw['lines'][:1],self.raw['lines'][1:]):
            raw = dict(self.raw,lines=rows)
            with self.subTest(rows=len(rows)):
                if self.path.exists():self.path.unlink()
                codec.write(self.path,self.inputs,raw)
                self.assertEqual(encoded(codec.load(self.path,self.inputs)),encoded(raw))

    def test_bad_indices_versions_roles_and_unqueried_identity_reject(self):
        """All entries are checked, independent of current query or logical digest."""
        original = self.document()
        mutations = []
        for index in (True,False,-1,4,1.0,None,'0'):
            bad = copy.deepcopy(original);bad['lines'][0]['contributors'][0][0 if isinstance(bad['lines'][0]['contributors'][0],list) else 'identity'] = index;mutations.append(bad)
        for change in (dict(format='android-raw-contributors/2'),dict(schema_version=True),dict(extra=None),
                       dict(raw=dict(original['raw'],lines=[])),dict(logical={'size':True,'sha256':'a'*64})):
            mutations.append(dict(original,**change))
        for key in codec.IDENTITY_FIELDS:
            bad = copy.deepcopy(original);bad['classes' if 'classes' in bad and key in codec.CLASS_FIELDS else 'identities'][-1].pop(key);mutations.append(bad)
        bad = copy.deepcopy(original);bad['identities'].append(dict(bad['identities'][0]));mutations.append(bad)
        bad = copy.deepcopy(original);bad['identities'].append(dict(bad['identities'][0],class_id='unused'));mutations.append(bad)
        for key,value in (('covered',True),('original_line',0),('original_line',-1),('missed',1.0),('class_name','inline')):
            bad = copy.deepcopy(original);c=bad['lines'][0]['contributors'][0]
            if isinstance(c,list):
                if key in codec.FACT_FIELDS:c[1+codec.FACT_FIELDS.index(key)]=value
                else:c.append(value)
            else:c[key]=value
            mutations.append(bad)
        bad = copy.deepcopy(original);bad['lines'].append(copy.deepcopy(bad['lines'][-1]));mutations.append(bad)
        bad = copy.deepcopy(original);bad['lines'][-1]['state']='altered';mutations.append(bad)
        for index,bad in enumerate(mutations):
            with self.subTest(index=index),self.assertRaises((ValueError,TypeError)):
                codec.decode(bad,self.inputs)
        self.assertEqual(encoded(codec.load(self.path,self.inputs)),encoded(self.raw))

    def test_writer_rejects_unknown_missing_identity_and_non_json_types(self):
        """Unsupported contributor extensions fail visibly instead of losing facts."""
        for key,value in [('new_field',None),('class_id',None),('method',''),('smap_sha256','bad'),('covered',True)]:
            raw=copy.deepcopy(self.raw);raw['lines'][0]['contributors'][0][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):codec.write(self.path,self.inputs,raw)
        raw=copy.deepcopy(self.raw);raw['lines'][0]['contributors'][0].pop('method')
        with self.assertRaises(ValueError):codec.write(self.path,self.inputs,raw)
        raw=copy.deepcopy(self.raw);raw['extension']['float']=float('nan')
        with self.assertRaises(ValueError):codec.write(self.path,self.inputs,raw)

    def test_legacy_input_policy_and_mixed_bytes(self):
        """Legacy full/raw remain verbatim; policy and physical roles never substitute."""
        doc=self.document()
        self.assertEqual(codec.decode(copy.deepcopy(self.raw),{}),self.raw)
        for inputs in ({},{'raw_storage':codec.FORMAT},{**self.inputs,'raw_storage':'unknown'}):
            with self.assertRaises(ValueError):codec.decode(copy.deepcopy(doc),inputs)
        with self.assertRaises(ValueError):codec.decode(copy.deepcopy(self.raw),self.inputs)

    def test_capacity_truncation_utf8_duplicates_and_actual_byte_binding(self):
        """A→B→A bytes cannot borrow an independent physical scan's identity."""
        self.document();saved=self.path.read_bytes();expected=file_identity(self.path)
        with patch.object(codec,'MAX_PHYSICAL_BYTES',len(saved)-1),self.assertRaises(ValueError):codec.load(self.path,self.inputs)
        with patch.object(codec,'MAX_LOGICAL_BYTES',1),self.assertRaises(ValueError):codec.load(self.path,self.inputs)
        for value in (saved[:-5],saved+b'\xff',saved.decode().encode('utf-16'),saved.replace(b'"schema_version":1',b'"schema_version":1,"schema_version":1',1)):
            self.path.write_bytes(value)
            with self.assertRaises((ValueError,UnicodeError)):codec.load(self.path,self.inputs)
        replacement=saved+b' '
        self.path.write_bytes(saved)
        class Swap:
            def __enter__(inner):return inner
            def __exit__(inner,*args):pass
            def read(inner,*args):return replacement
        with patch.object(Path,'open',return_value=Swap()),self.assertRaises(ValueError):
            codec.load(self.path,self.inputs,expected=expected)
        self.assertEqual(codec.load(self.path,self.inputs,expected=expected),self.raw)

    def test_formal_all_versions_bind_original_missed_positions(self):
        """Repeated names and differing original lines survive all delta roles."""
        from tests.storage.test_android_formal_evidence import AndroidFormalEvidenceTests
        from ioscoverage.storage import android_formal_evidence as formal
        fixture = AndroidFormalEvidenceTests();fixture.setUp()
        for row in fixture.raw+fixture.formal:
            for index,c in enumerate(row['contributors']):
                c['smap_sha256'] = 'b'*64
                c['class_id'] = str(index+1)
                c['original_line'] = index+7
        for version in formal.FORMATS:
            with self.subTest(version=version):
                if self.path.exists():self.path.unlink()
                raw = dict(schema_version=1,coverage_engine='jacoco',lines=fixture.raw)
                codec.write(self.path,self.inputs,raw)
                restored = codec.load(self.path,self.inputs)['lines']
                inputs = dict(fixture.inputs,formal_format=version)
                delta = formal.encode(inputs,fixture.raw,fixture.formal)
                self.assertEqual(encoded(formal.decode(delta,inputs,restored)['lines']),encoded(fixture.formal))
                swapped = copy.deepcopy(restored)
                swapped[0]['contributors'].reverse()
                with self.assertRaises(ValueError):formal.validate(delta,inputs,swapped)

    def test_post_logical_drift_rejects_then_repair_loads_fresh(self):
        """Logical success cannot excuse a changed export at the terminal boundary."""
        self.document()
        saved = self.path.read_bytes()
        expected = file_identity(self.path)
        original = codec.decode
        def drift(*args):
            result = original(*args)
            self.path.write_bytes(saved+b' ')
            return result
        with patch.object(codec,'decode',side_effect=drift),self.assertRaises(ValueError):
            codec.load(self.path,self.inputs,expected=expected)
        self.path.write_bytes(saved)
        self.assertEqual(encoded(codec.load(self.path,self.inputs,expected=expected)),encoded(self.raw))

    def test_exact_capacity_and_export_descriptor_json_types(self):
        """Capacity equality succeeds; numeric coercion never authorizes physical identity."""
        doc = self.document()
        expected = file_identity(self.path)
        with patch.object(codec,'MAX_PHYSICAL_BYTES',expected['size']), \
                patch.object(codec,'MAX_LOGICAL_BYTES',doc['logical']['size']):
            self.assertEqual(codec.load(self.path,self.inputs,expected=expected),self.raw)
        for change in (dict(size=float(expected['size'])),dict(size=True),dict(size=-1),dict(sha256=None),dict(extra='role')):
            with self.subTest(change=change),self.assertRaises(ValueError):
                codec.load(self.path,self.inputs,expected=dict(expected,**change))

    def test_missing_row_fields_and_counter_types_reject_without_losing_extensions(self):
        """Required line facts remain typed; unrelated JSON extensions stay lossless."""
        for field in ('covered','missed','state','source_root_id','path','line','contributors'):
            raw = copy.deepcopy(self.raw)
            raw['lines'][-1].pop(field)
            with self.subTest(field=field),self.assertRaises(ValueError):
                codec.write(self.path,self.inputs,raw)
        for field,value in (('covered',True),('missed',0.0),('state','future')):
            raw = copy.deepcopy(self.raw)
            raw['lines'][-1][field] = value
            with self.subTest(field=field),self.assertRaises(ValueError):
                codec.write(self.path,self.inputs,raw)

    def test_legacy_coordinates_required_without_any_reference_marker(self):
        """Complete readers and replacement proof require original scalar coordinates."""
        valid = copy.deepcopy(self.raw)
        valid['lines'][0]['source_index'] = {'extension':[None,True,1.0,'源码']}
        self.assertIs(codec.decode(valid,{}),valid)
        # Keep optional legacy metadata, counters, contributors and extensions verbatim.
        minimal = dict(lines=[dict(source_root_id='main',path='A.java',line=1,
            source_index=False,extension={'kept':None})],extension=['kept',1.0])
        self.assertIs(codec.decode(minimal,{}),minimal)
        self.assertEqual(codec.decode(dict(lines=[]),{}),dict(lines=[]))
        for marker in (False,True):
            for field in ('source_root_id','path','line'):
                damaged = copy.deepcopy(valid)
                damaged['lines'][-1].pop(field)
                if marker:damaged['lines'][-1]['source_index'] = 0
                with self.subTest(marker=marker,field=field),self.assertRaisesRegex(ValueError,'legacy raw coordinate'):
                    codec.decode(damaged,{})
        for field,value in (('source_root_id',[]),('source_root_id',None),('path',{}),
                ('path',False),('line',[]),('line',True),('line',1.0)):
            damaged = copy.deepcopy(valid);damaged['lines'][-1][field]=value
            with self.subTest(field=field,value=value),self.assertRaisesRegex(ValueError,'legacy raw coordinate'):
                codec.decode(damaged,{})
        for damaged in (None,[],{},dict(lines={}),dict(lines=[None])):
            with self.subTest(document=damaged),self.assertRaisesRegex(ValueError,'legacy raw coordinate'):
                codec.decode(damaged,{})
