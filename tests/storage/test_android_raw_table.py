"""MR raw table validation remains complete before A10 residency reduction."""

from unittest.mock import patch

from ioscoverage.storage import android_raw
from tests.lifecycle import test_android_independent_cleanup as independent
from tests.storage import test_android_raw_residency as residency


class AndroidRawTableReadTests(residency.AndroidRawResidencyTests):
    """Run complete damage/source/drift cases under new and legacy input policies."""

    def setUp(self):
        """New-format fixtures declare policy before input hashing; legacy stays legacy."""
        original = independent.AndroidIndependentCleanupTests.setUp
        def configured(fixture):
            if getattr(fixture,'independent_format',None):
                fixture.raw_storage = getattr(self,'raw_storage',android_raw.FORMAT)
            return original(fixture)
        self.addCleanup(patch.stopall)
        patch.object(independent.AndroidIndependentCleanupTests,'setUp',configured).start()

    def test_empty_query_still_rejects_bad_table_and_indices_then_repairs(self):
        """Rebound physical completion cannot hide damage outside the MR query."""
        import copy
        import json
        from ioscoverage.storage.android_evidence import load,file_identity
        f,store = self.fixture(external=True)
        path,marker = f.new/'line-evidence.json',f.new/'complete.json'
        saved,completion = path.read_bytes(),marker.read_bytes()
        document = json.loads(saved)
        cases=[]
        for index in (True,-1,len(document['identities'])):
            bad = copy.deepcopy(document)
            bad['lines'][0]['contributors'][0][0 if isinstance(bad['lines'][0]['contributors'][0],list) else 'identity'] = index
            cases.append(bad)
        bad = copy.deepcopy(document);bad['classes' if 'classes' in bad else 'identities'][-1].pop('smap_sha256');cases.append(bad)
        for bad in cases:
            path.write_text(json.dumps(bad))
            complete = json.loads(completion)
            complete['outputs']['line-evidence.json'] = file_identity(path)
            marker.write_text(json.dumps(complete))
            ref = next(r for r in f.refs() if r['input_set_sha256']==f.new.name)
            with self.assertRaises(ValueError):load(store,f.cycle,ref,line_coordinates=frozenset())
            path.write_bytes(saved);marker.write_bytes(completion)
            ref = next(r for r in f.refs() if r['input_set_sha256']==f.new.name)
            self.assertEqual(load(store,f.cycle,ref,line_coordinates=frozenset())['payload']['lines'],{})
