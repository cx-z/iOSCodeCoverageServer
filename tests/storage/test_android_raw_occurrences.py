"""Strict occurrence positions preserve complete raw types, facts and formal slots."""

import copy
from ioscoverage.storage import android_raw as codec
from ioscoverage.analysis.android.publication import encoded
from tests.storage import test_android_raw as parent
from tests.storage import test_android_raw_table as reader
from tests.storage import test_android_raw_sources as sources


class AndroidRawOccurrenceCodecTests(parent.AndroidRawCodecTests):
    """Exercise the full original codec contract plus all positional roles."""

    raw_storage = codec.OCCURRENCE_FORMAT

    def test_positions_types_roles_and_total_preserving_swaps(self):
        """Every array slot is typed and all distinguishable swaps break full proof."""
        doc=self.document();cases=[]
        occurrence=doc['lines'][0]['contributors'][0]
        self.assertEqual(occurrence,[0,7,0,2])
        for position in range(4):
            for value in (True,False,1.0,None,'1',-1,[],{}):
                bad=copy.deepcopy(doc);bad['lines'][0]['contributors'][0][position]=value;cases.append(bad)
        for value in (None,{},dict(identity=0,original_line=7,covered=0,missed=2),
                [],[0],[0,7,0],[0,7,0,2,0],[[0,7,0,2]],'0123'):
            bad=copy.deepcopy(doc);bad['lines'][0]['contributors'][0]=value;cases.append(bad)
        for value in ([len(doc['identities']),7,0,2],[0,0,0,2],[0,7,0,0]):
            bad=copy.deepcopy(doc);bad['lines'][0]['contributors'][0]=value;cases.append(bad)
        # Both swapped values are legal ints; line and Build summary totals stay fixed.
        for a,b in ((0,1),(1,2),(2,3)):
            bad=copy.deepcopy(doc);c=bad['lines'][0]['contributors'][1];c[a],c[b]=c[b],c[a];cases.append(bad)
        bad=copy.deepcopy(doc);cs=bad['lines'][0]['contributors'];cs[0],cs[1]=cs[1],cs[0];cases.append(bad)
        bad=copy.deepcopy(doc);cs=bad['lines'][0]['contributors'];cs[0][3],cs[1][3]=1,3;cases.append(bad)
        for bad in cases:
            with self.subTest(case=bad['lines'][0]['contributors']),self.assertRaises(ValueError):codec.decode(bad,self.inputs)
        self.assertEqual(encoded(codec.load(self.path,self.inputs)),encoded(self.raw))

    def test_exact_tables_extensions_large_integers_and_older_roles(self):
        """All previous tables/metadata remain exact; the four old keys alone disappear."""
        c=self.raw['lines'][0]['contributors'][0]
        self.raw['lines'][0]['contributors'].extend([dict(c,method='另一个()V'),dict(c,original_line=2**80,covered=2**80,missed=0)])
        self.raw.update(occurrences=[True,1.0,None],identity_index={'kept':False})
        self.raw['lines'][-1]['identity_index']={'extension':[True,1.0,None]}
        doc=self.document()
        for version in (codec.FORMAT,codec.SOURCE_FORMAT,codec.CLASS_FORMAT):
            path=self.path.with_name(version.split('-')[-1].split('/')[0]+'.json')
            inputs=dict(self.inputs,raw_storage=version);codec.write(path,inputs,self.raw)
            old=__import__('json').loads(path.read_bytes())
            self.assertEqual(old['logical'],doc['logical'])
            if version==codec.CLASS_FORMAT:
                for key in ('classes','sources','identities','raw','logical'):self.assertEqual(old[key],doc[key])
            with self.assertRaises(ValueError):codec.decode(copy.deepcopy(old),self.inputs)
            with self.assertRaises(ValueError):codec.decode(copy.deepcopy(doc),inputs)
        self.assertEqual(encoded(codec.load(self.path,self.inputs)),encoded(self.raw))
        loaded=codec.load(self.path,self.inputs);loaded['lines'][0]['contributors'][0]['method']='changed'
        self.assertEqual(loaded['lines'][0]['contributors'][1]['method'],'f()V')

    def test_all_table_order_use_and_conflict_rules(self):
        """Array representation cannot weaken class/source/identity canonical ordering."""
        doc=self.document();cases=[]
        bad=copy.deepcopy(doc);bad['identities'][0],bad['identities'][1]=bad['identities'][1],bad['identities'][0]
        for row in bad['lines']:
            for c in row['contributors']:
                if c[0] in (0,1):c[0]=1-c[0]
        cases.append(bad)
        for table in ('classes','sources','identities'):
            bad=copy.deepcopy(doc);bad[table].append(copy.deepcopy(bad[table][0]));cases.append(bad)
            bad=copy.deepcopy(doc);bad[table].append(dict(bad[table][0]));
            bad[table][-1][{'classes':'class_id','sources':'path','identities':'method'}[table]]='unused';cases.append(bad)
        for bad in cases:
            with self.assertRaises(ValueError):codec.decode(bad,self.inputs)
        self.path.unlink()
        sources.AndroidRawSourceCodecTests.test_all_source_roles_indices_and_global_restored_duplicates_reject(self)

    def test_reference_conflicts_reject_before_creation(self):
        """Unsupported occurrence fields never overwrite originals; row scope is separate."""
        for key in ('identity','identity_index','class_index','occurrences'):
            raw=copy.deepcopy(self.raw);raw['lines'][0]['contributors'][0][key]={'keep':[None,True,1.0]}
            before=encoded(raw)
            with self.assertRaisesRegex(ValueError,'unsupported Android contributor fields'):
                codec.write(self.path,self.inputs,raw)
            self.assertFalse(self.path.exists());self.assertEqual(encoded(raw),before)
        sources.AndroidRawSourceCodecTests.test_reference_key_conflict_rejects_before_creation_without_losing_value(self)


class AndroidRawOccurrenceReadTests(reader.AndroidRawTableReadTests):
    """Full source/owner, unqueried corruption and drift checks precede residency."""

    raw_storage = codec.OCCURRENCE_FORMAT
