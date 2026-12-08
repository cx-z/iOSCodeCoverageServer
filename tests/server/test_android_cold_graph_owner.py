"""Graph proofs live only in the real resolver Future owner's snapshot call."""

import threading
import unittest
from concurrent.futures import Future,ThreadPoolExecutor
from types import MethodType,SimpleNamespace
from unittest.mock import patch

from ioscoverage.analysis.android import structure_storage
from ioscoverage.server.mr_coverage_resolver import MergeRequestCoverageResolver
from ioscoverage.storage.reports import CoverageReportStore,CoverageReportError
from tests.server import test_android_shared_fixed_resolver as shared


class AndroidColdGraphOwnerTests(unittest.TestCase):
    """Use full discovery, selection, loading, formal reading and fixed Git."""

    def setUp(self):
        """Keep every actual candidate and restore real resolver entrypoints."""
        self.f=shared.AndroidSharedFixedResolverTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.store,self.resolver=self.f.store,self.f.resolver
        self.store.get_mr_evidence_references=MethodType(CoverageReportStore.get_mr_evidence_references,self.store)

    def test_new_instance_and_new_run_reprove_without_changing_issued_detail(self):
        """Fresh caches and a new discovery key own new sets; hot views scan nothing."""
        with patch.object(structure_storage,'rows',wraps=structure_storage.rows) as graph:
            first=self.f.resolve();detail=self.f.f.detail(first)
            self.assertEqual(graph.call_count,1)
            self.assertEqual(self.f.resolve(),first)
            self.assertEqual(graph.call_count,1)
            extra=dict(self.f.f.disk.run_inputs[0],id='00000000-0000-0000-0000-000000000009')
            self.f.f.disk.publish(dict(self.f.f.disk.inputs,runs=self.f.f.disk.run_inputs+[extra]),self.f.f.padding)
            # Publication independently proves the fixed object before the new
            # online owner begins; count that offline work separately.
            publication_count=graph.call_count
            self.assertGreater(publication_count,1)
            second=self.f.resolve()
            self.assertNotEqual(first['presentation_id'],second['presentation_id'])
            self.assertEqual(graph.call_count,publication_count+1)
            self.assertEqual(self.f.f.detail(first),detail)
            fresh=MergeRequestCoverageResolver(self.resolver.gitlab_client,self.resolver.coverage_store,
                                               self.resolver.analysis_state_store,self.store)
            third=fresh.resolve_presentation(self.f.f.url,'123')
            self.assertEqual(second,third)
            self.assertEqual(graph.call_count,publication_count+2)

    def test_same_key_failure_propagates_and_retry_starts_a_new_graph_proof(self):
        """Waiters share a failed owner; a repaired retry repeats full proof."""
        entered,release,joined=threading.Event(),threading.Event(),threading.Event()
        result=Future.result
        def failed(path,**kwargs):
            """Hold every attempted graph proof until a real Future waiter joins."""
            entered.set()
            if not release.wait(8):raise RuntimeError('gate timeout')
            raise ValueError('injected graph failure')
            yield
        def waited(future,*args,**kwargs):
            """Observe only this resolver's waiters."""
            with self.resolver._presentation_lock:
                if future in self.resolver._projection_pending.values():joined.set()
            return result(future,*args,**kwargs)
        with patch.object(structure_storage,'rows',failed),patch.object(Future,'result',waited),ThreadPoolExecutor(max_workers=2) as pool:
            try:
                first=pool.submit(self.f.resolve)
                self.assertTrue(entered.wait(5))
                second=pool.submit(self.f.resolve)
                self.assertTrue(joined.wait(5))
            finally:release.set()
            for pending in (first,second):
                with self.assertRaises(CoverageReportError):pending.result(8)
        self.assertFalse(self.resolver._projection_pending)
        self.assertFalse(self.resolver._presentations)
        with patch.object(structure_storage,'rows',wraps=structure_storage.rows) as graph:
            self.f.resolve()
            self.assertEqual(graph.call_count,1)

    def test_new_success_generation_reproves_and_preserves_prior_issued_details(self):
        """A new formal/current-raw edge gets a new owner even for the same graph."""
        from ioscoverage.lifecycle.cleanup import _FixedAnalysisState
        from ioscoverage.storage.android_formal_contract import FIXED_FORMAT
        from tests.lifecycle import test_android_formal_raw_reference as formal
        first=self.f.resolve();detail=self.f.f.detail(first)
        disk=self.f.f.disk
        extra=dict(disk.run_inputs[0],id='00000000-0000-0000-0000-000000000010')
        raw=disk.publish(dict(disk.inputs,runs=disk.run_inputs+[extra]),self.f.f.padding)
        publisher=formal.AndroidFormalRawReferenceTests()
        publisher.f,publisher.store,publisher.formal_format=disk,self.store,FIXED_FORMAT
        directory,_=publisher.formal(raw)
        state=dict(publisher.state(directory),cycle_id=disk.cycle,status='succeeded')
        state['latest_success_generation']=2
        self.store.state_store=_FixedAnalysisState(state)
        self.resolver.analysis_state_store=SimpleNamespace(get_state=lambda *a:dict(state))
        with patch.object(structure_storage,'rows',wraps=structure_storage.rows) as graph:
            second=self.f.resolve()
            self.assertEqual(graph.call_count,1)
        self.assertEqual(second['report']['generation'],2)
        self.assertNotEqual(first['presentation_id'],second['presentation_id'])
        self.assertEqual(self.f.f.detail(first),detail)

    def test_warm_online_snapshot_cannot_authorize_nonempty_offline_apply(self):
        """Real A07 reproof/apply is independent and keeps issued contents frozen."""
        first=self.f.resolve();detail=self.f.f.detail(first)
        disk=self.f.f.disk
        with patch.object(structure_storage,'rows',wraps=structure_storage.rows) as graph:
            plan=disk.cleaner.run()
            self.assertEqual(len(plan['candidates']),1)
            count=graph.call_count
            self.assertGreater(count,0)
            disk.cleaner.run(True,plan)
            self.assertGreater(graph.call_count,count)
        self.assertFalse(disk.old.exists())
        self.assertEqual(self.f.f.detail(first),detail)
        with patch.object(structure_storage,'rows',wraps=structure_storage.rows) as graph:
            second=self.f.resolve()
            self.assertEqual(graph.call_count,1)
        self.assertEqual(first['projection'],second['projection'])
        self.assertEqual(self.f.f.detail(second)['lines'],detail['lines'])

    def _assert_transient_bound_role_rejects_snapshot(self, role):
        """Exercise the reported first-proof substitution through the full resolver."""
        import gzip
        import json
        from ioscoverage.analysis.android.publication import file_identity
        from ioscoverage.storage import android_fixed_contract as fixed
        from ioscoverage.storage.android_formal_contract import FIXED_FORMAT
        from ioscoverage.lifecycle.cleanup import _FixedAnalysisState
        from tests.lifecycle import test_android_formal_raw_reference as formal
        disk=self.f.f.disk
        inputs=self.store._load_json(disk.new/'inputs.json')
        directory=fixed.object_directory(self.store,inputs)
        path=directory/('engine/method-structure.tsv.storage.json' if role=='descriptor' else 'engine/method-structure.tsv.gz')
        valid=path.read_bytes()
        if role=='descriptor':
            document=json.loads(valid);document['logical_sha256']='0'*64
            invalid=json.dumps(document).encode()
        else:
            invalid=gzip.compress(gzip.decompress(valid)+b'\n',compresslevel=1,mtime=0)
        path.write_bytes(invalid)
        marker=directory/'complete.json';complete=self.store._load_json(marker)
        complete['outputs'][path.relative_to(directory).as_posix()]=file_identity(path)
        marker.write_text(json.dumps(complete))
        for raw in [disk.old,disk.new]:
            reference=raw/fixed.REFERENCE;ref=self.store._load_json(reference)
            ref['completion']=file_identity(marker);reference.write_text(json.dumps(ref))
            completion=raw/'complete.json';declared=self.store._load_json(completion)
            declared['outputs'][fixed.REFERENCE]=file_identity(reference)
            completion.write_text(json.dumps(declared))
        publisher=formal.AndroidFormalRawReferenceTests()
        publisher.f,publisher.store,publisher.formal_format=disk,self.store,FIXED_FORMAT
        result,_=publisher.formal(disk.new)
        state=dict(publisher.state(result),cycle_id=disk.cycle,status='succeeded')
        self.store.state_store=_FixedAnalysisState(state)
        self.resolver.analysis_state_store=SimpleNamespace(get_state=lambda *a:dict(state))
        rows=structure_storage.rows
        calls=[]
        def transient(graph,**kwargs):
            """Replace once, restoring the original physical bytes after decoding."""
            calls.append(graph)
            if len(calls)==1:
                path.write_bytes(valid)
                try:yield from rows(graph,**kwargs)
                finally:path.write_bytes(invalid)
            else:yield from rows(graph,**kwargs)
        with patch.object(structure_storage,'rows',transient):
            with self.assertRaises(CoverageReportError) as error:self.f.resolve()
        self.assertEqual(error.exception.code,'report_result_invalid')
        self.assertGreater(len(calls),1)
        self.assertFalse(self.resolver._presentations)
        self.assertFalse(self.resolver._projection_pending)
        with self.assertRaises(CoverageReportError):self.store.get_report(disk.cycle)

    def test_descriptor_aba_cannot_issue_a_snapshot(self):
        """Formal/current-fixed consumers must reject the reported descriptor ABA."""
        self._assert_transient_bound_role_rejects_snapshot('descriptor')

    def test_gzip_aba_cannot_issue_a_snapshot(self):
        """Formal/current-fixed consumers must reject compressed-stream ABA too."""
        self._assert_transient_bound_role_rejects_snapshot('gzip')
