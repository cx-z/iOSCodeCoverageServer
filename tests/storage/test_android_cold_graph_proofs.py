"""Cold-owner graph reuse preserves byte proofs and independent edge duties."""

import copy
import json
import os
import unittest
from unittest.mock import patch

from ioscoverage.analysis.android import structure_storage
from ioscoverage.analysis.android.publication import file_identity
from ioscoverage.storage import android_fixed_contract as fixed
from ioscoverage.storage.android_evidence import load
from ioscoverage.storage.android_selection import selection
from ioscoverage.storage.reports import CoverageReportError
from tests.lifecycle import test_android_shared_fixed as shared


class AndroidColdGraphProofTests(unittest.TestCase):
    """Exercise actual completion/hash/codec paths on private published fixtures."""

    def setUp(self):
        """Share one exact object across two independent Run sets."""
        self.f = shared.AndroidSharedFixedTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.store,self.disk = self.f.store,self.f.f
        self.proofs = set()
        self.outputs = self.store._load_json(self.disk.new/'complete.json')['outputs']

    def resolve(self):
        """Reuse only this invocation's immutable proof keys."""
        return fixed.resolve(self.store,self.disk.new,self.f.inputs,self.outputs,
                             validated_graphs=self.proofs)

    def test_selection_load_and_formal_share_only_logical_graph_proof(self):
        """Every edge and full physical scan remains; complete results are equal."""
        directory,inputs = self.f.publisher.formal(self.disk.new)
        from ioscoverage.storage.android_formal_contract import resolve as formal
        expected = self.store.get_mr_evidence(self.disk.cycle,{'coverage_engine':'jacoco'},self.disk.refs())
        with patch.object(structure_storage,'rows',wraps=structure_storage.rows) as graph, \
                patch.object(self.store,'_validate_result_directory',wraps=self.store._validate_result_directory) as physical:
            actual = self.store.get_mr_evidence(self.disk.cycle,{'coverage_engine':'jacoco'},
                                               self.disk.refs(),validated_graphs=self.proofs)
            formal(self.store,inputs,full=False,validated_graphs=self.proofs)
            self.assertEqual(graph.call_count,1)
            self.assertGreater(physical.call_count,1)
        self.assertEqual(actual,expected)
        self.assertEqual(len(self.proofs),1)
        self.assertTrue(all(isinstance(value,(str,int)) for proof in self.proofs for value in proof))
        actual[0]['inputs']['engine']['policy']='mutated consumer'
        actual[0]['payload']['lines'].clear()
        reread = self.store.get_mr_evidence(self.disk.cycle,{'coverage_engine':'jacoco'},
                                           self.disk.refs(),validated_graphs=self.proofs)
        self.assertEqual(reread,expected)

    def test_hit_still_rejects_all_physical_roles_and_same_stat_replacement(self):
        """Neither path nor unchanged size/mtime bypasses SHA after a successful hit."""
        self.resolve()
        for name in list(self.f.fixed['outputs'])+['inputs.json','complete.json']:
            path = self.f.fixed['directory']/name
            saved,stat = path.read_bytes(),path.stat()
            for missing in (False,True):
                with self.subTest(role=name,missing=missing):
                    path.unlink()
                    if not missing:
                        path.write_bytes(b'x'*len(saved))
                        os.utime(path,ns=(stat.st_atime_ns,stat.st_mtime_ns))
                    with self.assertRaises((ValueError,CoverageReportError)):
                        self.resolve()
                    if path.exists():path.unlink()
                    path.write_bytes(saved)
            self.resolve()
        nested = self.f.fixed['directory']/'engine/complete.json'
        nested.write_text('{}')
        with self.assertRaises(CoverageReportError):self.resolve()
        nested.unlink()
        self.resolve()

    def test_failed_first_stream_and_drift_cannot_seed_proof(self):
        """Partial codec consumption or post-stream byte drift never records success."""
        rows = structure_storage.rows
        def failed(path,**kwargs):
            """Fail after yielding a real row, before EOF/logical proof."""
            yield next(rows(path,**kwargs))
            raise ValueError('injected partial graph')
        with patch.object(structure_storage,'rows',failed):
            with self.assertRaises(ValueError):self.resolve()
        self.assertFalse(self.proofs)
        path = self.f.fixed['directory']/'engine/method-structure.tsv.storage.json'
        saved = path.read_bytes()
        def drift(graph,**kwargs):
            """Change a descriptor after exhaustion but before memoization."""
            yield from rows(graph,**kwargs)
            path.write_bytes(saved+b' ')
        with patch.object(structure_storage,'rows',drift):
            with self.assertRaises(ValueError):self.resolve()
        self.assertFalse(self.proofs)
        path.write_bytes(saved)
        with patch.object(structure_storage,'rows',wraps=rows) as graph:
            self.resolve()
            self.assertEqual(graph.call_count,1)
        self.assertEqual(len(self.proofs),1)

    def test_new_completion_identity_must_reprove_logical_bytes(self):
        """Rebinding the physical descriptor cannot inherit an older logical proof."""
        self.resolve()
        descriptor = self.f.fixed['directory']/'engine/method-structure.tsv.storage.json'
        value = json.loads(descriptor.read_bytes());value['logical_sha256']='0'*64
        descriptor.write_text(json.dumps(value))
        marker = self.f.fixed['directory']/'complete.json'
        complete = json.loads(marker.read_bytes())
        complete['outputs']['engine/method-structure.tsv.storage.json']=file_identity(descriptor)
        marker.write_text(json.dumps(complete))
        reference = self.disk.new/fixed.REFERENCE
        ref = json.loads(reference.read_bytes());ref['completion']=file_identity(marker)
        reference.write_text(json.dumps(ref))
        self.outputs[fixed.REFERENCE]=file_identity(reference)
        with patch.object(structure_storage,'rows',wraps=structure_storage.rows) as graph:
            with self.assertRaises(ValueError):self.resolve()
            self.assertEqual(graph.call_count,1)
        self.assertEqual(len(self.proofs),1)

    def test_distinct_fixed_inputs_and_objects_never_share_proof(self):
        """Build/source/tool/policy changes need their own exhaustive stream."""
        self.resolve()
        for field,value in [('build_id','00000000-0000-0000-0000-000000000001'),
                            ('manifest_sha256','f'*64),('git_sha','e'*40),
                            ('history_policy','next-policy'),
                            ('engine',dict(self.f.inputs['engine'],policy_source='c'*64))]:
            inputs = dict(self.f.inputs,**{field:value})
            directory = self.disk.publish(inputs)
            outputs = self.store._load_json(directory/'complete.json')['outputs']
            with patch.object(structure_storage,'rows',wraps=structure_storage.rows) as graph:
                fixed.resolve(self.store,directory,inputs,outputs,validated_graphs=self.proofs)
                self.assertEqual(graph.call_count,1)
        self.assertEqual(len(self.proofs),6)

    def test_edges_raw_and_keeper_drift_do_not_use_fixed_success(self):
        """Independent/raw completion and owner proofs are separate from fixed bytes."""
        self.resolve()
        for name in ('inputs.json',fixed.REFERENCE,'line-evidence.json','complete.json'):
            path = self.disk.new/name
            saved = path.read_bytes();path.write_bytes(b'x'*len(saved))
            with self.subTest(role=name),self.assertRaises((ValueError,CoverageReportError)):
                ref = next(r for r in self.disk.refs() if r['input_set_sha256']==self.disk.new.name)
                load(self.store,self.disk.cycle,ref,validated_graphs=self.proofs)
            path.write_bytes(saved)
        ref = self.disk.refs()[0]
        wrong = dict(ref,build_id='00000000-0000-0000-0000-000000000002')
        with self.assertRaises((ValueError,CoverageReportError)):
            load(self.store,self.disk.cycle,wrong,validated_graphs=self.proofs)
        from ioscoverage.storage.android_selection import metadata,validate
        item = metadata(self.store.analysis_root,self.disk.cycle,ref,validated_graphs=self.proofs)
        marker=item['directory']/'complete.json';saved=marker.read_bytes();marker.write_bytes(saved+b' ')
        with self.assertRaises(ValueError):validate(item,self.store.analysis_root,validated_graphs=self.proofs)
        marker.write_bytes(saved)

    def test_offline_selection_publication_and_apply_do_not_consume_online_proofs(self):
        """Real nonempty A07 and completed dependencies exhaust the codec afresh."""
        self.resolve()
        self.f.publisher.formal(self.disk.new)
        with patch.object(structure_storage,'rows',wraps=structure_storage.rows) as graph:
            proof = selection(self.store.analysis_root,self.disk.cycle,self.disk.refs())
            self.assertEqual(len(proof['duplicates']),1)
            self.assertGreater(graph.call_count,1)
            plan = self.disk.cleaner.run()
            self.assertEqual(len(plan['candidates']),1)
            count=graph.call_count
            self.disk.cleaner.run(True,copy.deepcopy(plan))
            self.assertGreater(graph.call_count,count)
        self.assertFalse(self.disk.old.exists())
        self.assertTrue(self.f.fixed['directory'].exists())

    def test_zero_candidates_and_fresh_owner_do_not_retain_proofs(self):
        """No-op selection costs no graph; independent reads start from empty state."""
        self.assertEqual(selection(self.store.analysis_root,self.disk.cycle,[],validated_graphs=self.proofs)['references'],[])
        self.assertFalse(self.proofs)
        with patch.object(structure_storage,'rows',wraps=structure_storage.rows) as graph:
            self.resolve();self.resolve()
            self.assertEqual(graph.call_count,1)
            self.proofs=set()
            self.resolve()
            self.assertEqual(graph.call_count,2)

    def test_hit_rechecks_graph_at_the_original_later_read_boundary(self):
        """Drift after the full physical scan cannot hide behind a prior proof."""
        self.resolve()
        validate=self.store._validate_result_directory
        directory=self.f.fixed['directory']
        graph=directory/'engine/method-structure.tsv.gz'
        plain=directory/'engine/method-structure.tsv'
        saved=graph.read_bytes()
        for mirror in (False,True):
            def drift(*args,**kwargs):
                """Mutate only after the real complete inventory/SHA pass."""
                result=validate(*args,**kwargs)
                if mirror:plain.write_bytes(b'new undeclared mirror')
                else:graph.write_bytes(b'x'*len(saved))
                return result
            with self.subTest(mirror=mirror),patch.object(self.store,'_validate_result_directory',drift):
                with self.assertRaises(ValueError):self.resolve()
            graph.write_bytes(saved)
            if plain.exists():plain.unlink()
        self.resolve()

    def test_same_inventory_with_new_physical_completion_reproves(self):
        """Even whitespace-only marker replacement has a distinct physical identity."""
        self.resolve()
        marker=self.f.fixed['directory']/'complete.json'
        marker.write_bytes(marker.read_bytes()+b'\n')
        reference=self.disk.new/fixed.REFERENCE
        ref=json.loads(reference.read_bytes());ref['completion']=file_identity(marker)
        reference.write_text(json.dumps(ref))
        self.outputs[fixed.REFERENCE]=file_identity(reference)
        with patch.object(structure_storage,'rows',wraps=structure_storage.rows) as graph:
            self.resolve()
            self.assertEqual(graph.call_count,1)
        self.assertEqual(len(self.proofs),2)

    def _assert_transient_bytes_do_not_seed_proof(self, role):
        """Reproduce physical A / decoded B / restored A with real codec bytes."""
        import gzip
        directory=self.f.fixed['directory']
        path=directory/('engine/method-structure.tsv.storage.json' if role=='descriptor' else 'engine/method-structure.tsv.gz')
        valid=path.read_bytes()
        if role=='descriptor':
            document=json.loads(valid);document['logical_sha256']='0'*64
            invalid=json.dumps(document).encode()
        else:
            invalid=gzip.compress(gzip.decompress(valid)+b'\n',compresslevel=1,mtime=0)
        path.write_bytes(invalid)
        marker=directory/'complete.json';complete=json.loads(marker.read_bytes())
        complete['outputs'][path.relative_to(directory).as_posix()]=file_identity(path)
        marker.write_text(json.dumps(complete))
        reference=self.disk.new/fixed.REFERENCE;ref=json.loads(reference.read_bytes())
        ref['completion']=file_identity(marker);reference.write_text(json.dumps(ref))
        self.outputs[fixed.REFERENCE]=file_identity(reference)
        rows=structure_storage.rows
        def transient(graph,**kwargs):
            """Both path hash passes see A; only the actual codec sees B."""
            path.write_bytes(valid)
            try:yield from rows(graph,**kwargs)
            finally:path.write_bytes(invalid)
        with patch.object(structure_storage,'rows',transient):
            with self.assertRaisesRegex(ValueError,'physical'):
                self.resolve()
        self.assertFalse(self.proofs)
        with self.assertRaises(ValueError):self.resolve()
        self.assertFalse(self.proofs)

    def test_descriptor_replacement_then_restore_cannot_poison_first_proof(self):
        """A different parsed descriptor must not authorize the original A bytes."""
        self._assert_transient_bytes_do_not_seed_proof('descriptor')

    def test_gzip_replacement_then_restore_cannot_poison_first_proof(self):
        """A different consumed compressed stream must not authorize original A."""
        self._assert_transient_bytes_do_not_seed_proof('gzip')
