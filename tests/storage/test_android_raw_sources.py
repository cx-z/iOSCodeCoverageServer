"""Result-local source identities retain the complete contributor/raw contract."""

import copy
import json
from ioscoverage.storage import android_raw as codec
from ioscoverage.analysis.android.publication import encoded
from tests.storage import test_android_raw as parent
from tests.storage import test_android_raw_table as reader


class AndroidRawSourceCodecTests(parent.AndroidRawCodecTests):
    """Run all original codec failures and positional formal proofs under the new policy."""

    raw_storage = codec.SOURCE_FORMAT

    def test_source_pairs_types_order_extensions_and_legacy_bytes(self):
        """Exact root/path pairs alone share; source/reason JSON and /1 stay lossless."""
        row = self.raw['lines'][0]
        self.raw['lines'].extend([dict(row,source_root_id='other',line=4),
            dict(row,path='另一个/源码.java',line=5),dict(row,line=8)])
        self.raw['extension']['sources'] = [None,True,1.0]
        doc = self.document()
        self.assertEqual([r['source_index'] for r in doc['lines']],[0,1,0,2,3,0])
        self.assertEqual(len(doc['sources']),4)
        self.assertTrue(all('path' not in r and 'source_root_id' not in r for r in doc['lines']))
        self.assertEqual(encoded(codec.load(self.path,self.inputs)),encoded(self.raw))
        legacy = self.path.with_name('old.json')
        codec.write(legacy,dict(self.inputs,raw_storage=codec.FORMAT),self.raw)
        old = json.loads(legacy.read_bytes())
        self.assertNotIn('sources',old)
        self.assertEqual(old['identities'],doc['identities'])
        self.assertEqual(old['logical'],doc['logical'])
        self.assertEqual(codec.load(legacy,dict(self.inputs,raw_storage=codec.FORMAT)),self.raw)
        missing = copy.deepcopy(doc);missing.pop('format')
        with self.assertRaises(ValueError):codec.decode(missing,{})
        for document,policy in ((doc,codec.FORMAT),(old,codec.SOURCE_FORMAT)):
            with self.assertRaises(ValueError):codec.decode(copy.deepcopy(document),dict(self.inputs,raw_storage=policy))

    def test_all_source_roles_indices_and_global_restored_duplicates_reject(self):
        """Reject unused/duplicate/reordered tables and damage beyond any MR bounds."""
        doc = self.document()
        cases = []
        for value in (True,False,0.0,-1,len(doc['sources']),None,'0'):
            bad = copy.deepcopy(doc);bad['lines'][-1]['source_index'] = value;cases.append(bad)
        for table in (None,{},[{}],[dict(doc['sources'][0],extra=True)],
                doc['sources']+[doc['sources'][0]],doc['sources']+[dict(source_root_id='unused',path='Z.java')],
                list(reversed(doc['sources']))):
            bad = copy.deepcopy(doc);bad['sources'] = table;cases.append(bad)
        for field,value in (('source_root_id',True),('source_root_id',''),('path','../bad'),('path','/bad'),('path','a\\b'),('path',None)):
            bad = copy.deepcopy(doc);bad['sources'][-1][field]=value;cases.append(bad)
        for field in ('path','source_root_id'):
            bad=copy.deepcopy(doc);bad['lines'][-1][field]='mixed';cases.append(bad)
        bad=copy.deepcopy(doc);del bad['lines'][-1]['source_index'];cases.append(bad)
        bad=copy.deepcopy(doc);bad['lines'][-1]['line']=doc['lines'][0]['line'];cases.append(bad)
        bad=copy.deepcopy(doc);bad['sources'][0]['path']='changed.java';cases.append(bad)
        for n,bad in enumerate(cases):
            with self.subTest(case=n),self.assertRaises(ValueError):codec.decode(bad,self.inputs)
        self.assertEqual(codec.load(self.path,self.inputs),self.raw)

    def test_reference_key_conflict_rejects_before_creation_without_losing_value(self):
        """A user extension cannot be overwritten by the new physical reference role."""
        self.raw['lines'][-1]['source_index'] = {'keep':[None,True,1.0]}
        before=encoded(self.raw)
        with self.assertRaisesRegex(ValueError,'conflicts'):codec.write(self.path,self.inputs,self.raw)
        self.assertFalse(self.path.exists())
        self.assertEqual(encoded(self.raw),before)
        self.assertEqual(codec.decode(copy.deepcopy(self.raw),{}),self.raw)
        codec.write(self.path,dict(self.inputs,raw_storage=codec.FORMAT),self.raw)
        self.assertEqual(codec.load(self.path,dict(self.inputs,raw_storage=codec.FORMAT)),self.raw)


class AndroidRawSourceReadTests(reader.AndroidRawTableReadTests):
    """Repeat complete reader, source binding, retry and A10 residency failures."""

    raw_storage = codec.SOURCE_FORMAT
