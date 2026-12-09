"""Exact class bindings factor only inside an ordered contributor identity table."""

import copy
import json
from ioscoverage.storage import android_raw as codec
from ioscoverage.analysis.android.publication import encoded
from tests.storage import test_android_raw as parent
from tests.storage import test_android_raw_table as reader
from tests.storage import test_android_raw_sources as sources


class AndroidRawClassCodecTests(parent.AndroidRawCodecTests):
    """Full logical/physical failures and positional formal proofs use the new format."""

    raw_storage = codec.CLASS_FORMAT

    def test_exact_four_fields_methods_unicode_and_old_bytes(self):
        """Every differing class field remains distinct; each original method stays local."""
        c=self.raw['lines'][0]['contributors'][0]
        self.raw['lines'][0]['contributors'].extend([dict(c,method='另一个()V'),
            dict(c,class_name='源码/类'),dict(c,method='third()V'),dict(c)])
        self.raw.update(classes=[None,True,1.0],class_index={'metadata kept':False})
        self.raw['extension'].update(classes=[None,True,1.0],class_index={'kept':False})
        self.raw['lines'][-1]['class_index']={'row extension':[1.0,True]}
        doc=self.document()
        self.assertEqual(len(doc['identities']),7)
        self.assertEqual(len(doc['classes']),5)
        self.assertEqual([v['class_index'] for v in doc['identities']],[0,1,2,3,0,4,0])
        self.assertTrue(all(set(v)=={'class_index','method'} for v in doc['identities']))
        self.assertEqual(encoded(codec.load(self.path,self.inputs)),encoded(self.raw))
        self.assertEqual([v['method'] for v in doc['identities']],
            ['f()V','f()V','f()V','f()V','另一个()V','f()V','third()V'])
        for version in (codec.FORMAT,codec.SOURCE_FORMAT):
            old=self.path.with_name(version.split('-')[-1].split('/')[0]+'.json')
            codec.write(old,dict(self.inputs,raw_storage=version),self.raw)
            wire=json.loads(old.read_bytes())
            self.assertNotIn('classes',wire)
            self.assertEqual(wire['logical'],doc['logical'])
            self.assertEqual(codec.load(old,dict(self.inputs,raw_storage=version)),self.raw)
            with self.assertRaises(ValueError):codec.decode(copy.deepcopy(doc),dict(self.inputs,raw_storage=version))
            with self.assertRaises(ValueError):codec.decode(wire,self.inputs)
        # References restored for one contributor are never mutable aliases of another.
        loaded=codec.load(self.path,self.inputs)
        loaded['lines'][0]['contributors'][0]['method']='changed'
        self.assertEqual(loaded['lines'][0]['contributors'][-1]['method'],'f()V')

    def test_class_roles_indices_order_uniqueness_use_and_types(self):
        """Validate the entire class table and every identity before trusting the proof."""
        doc=self.document();cases=[]
        for value in (True,False,0.0,-1,len(doc['classes']),None,'0'):
            bad=copy.deepcopy(doc);bad['identities'][-1]['class_index']=value;cases.append(bad)
        for table in (None,{},[{}],[dict(doc['classes'][0],method='inline')],
                doc['classes']+[doc['classes'][0]],doc['classes']+[dict(doc['classes'][0],class_id='unused')],
                list(reversed(doc['classes']))):
            bad=copy.deepcopy(doc);bad['classes']=table;cases.append(bad)
        for field in codec.CLASS_FIELDS:
            for value in (None,True,1,1.0,[],{},''):
                bad=copy.deepcopy(doc);bad['classes'][-1][field]=value;cases.append(bad)
        for field,value in (('class_sha256','A'*64),('smap_sha256','invalid'),
                ('class_name','inline'),('method',None),('method',True),('method',1.0),('method','')):
            bad=copy.deepcopy(doc)
            if field in ('class_sha256','smap_sha256'):bad['classes'][-1][field]=value
            else:bad['identities'][-1][field]=value
            cases.append(bad)
        bad=copy.deepcopy(doc);bad['identities'][-1].pop('class_index');cases.append(bad)
        bad=copy.deepcopy(doc);bad['identities'][-1]=dict(bad['identities'][0]);cases.append(bad)
        bad=copy.deepcopy(doc);bad['identities'].append(dict(bad['identities'][0],method='unused()V'));cases.append(bad)
        bad=copy.deepcopy(doc);bad['identities'][0],bad['identities'][1]=bad['identities'][1],bad['identities'][0]
        for row in bad['lines']:
            for c in row['contributors']:
                if c['identity'] in (0,1):c['identity']=1-c['identity']
        cases.append(bad) # Same logical facts still require canonical identity first use.
        bad=copy.deepcopy(doc);bad['classes'][0],bad['classes'][1]=bad['classes'][1],bad['classes'][0]
        for v in bad['identities']:
            if v['class_index'] in (0,1):v['class_index']=1-v['class_index']
        cases.append(bad) # Same expanded values and proof, noncanonical first-use order.
        for n,bad in enumerate(cases):
            with self.subTest(case=n),self.assertRaises(ValueError):codec.decode(bad,self.inputs)
        self.assertEqual(codec.load(self.path,self.inputs),self.raw)

    def test_reference_conflict_rejects_before_output_and_source_contract_remains(self):
        """Only identity roles acquire class references; extensions elsewhere survive."""
        self.raw['lines'][0]['contributors'][0]['class_index']={'original':True}
        before=encoded(self.raw)
        with self.assertRaisesRegex(ValueError,'unsupported Android contributor fields'):
            codec.write(self.path,self.inputs,self.raw)
        self.assertFalse(self.path.exists());self.assertEqual(encoded(self.raw),before)
        self.assertEqual(codec.decode(copy.deepcopy(self.raw),{}),self.raw)
        self.raw['lines'][0]['contributors'][0].pop('class_index')
        sources.AndroidRawSourceCodecTests.test_all_source_roles_indices_and_global_restored_duplicates_reject(self)


class AndroidRawClassReadTests(reader.AndroidRawTableReadTests):
    """Unqueried/source/owner/drift failures still precede A10 residency reduction."""

    raw_storage = codec.CLASS_FORMAT
