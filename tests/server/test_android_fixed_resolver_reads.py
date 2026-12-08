"""Real resolver entrypoints keep fixed-graph verification inside cold ownership."""

import threading
import unittest
from concurrent.futures import Future, ThreadPoolExecutor
from types import MethodType, SimpleNamespace
from unittest.mock import patch

from ioscoverage.analysis.android import structure_storage
from ioscoverage.server.mr_coverage_resolver import MergeRequestCoverageResolver
from ioscoverage.storage import android_selection
from ioscoverage.storage.reports import CoverageReportError
from ioscoverage.lifecycle.cleanup import _FixedAnalysisState
from tests.lifecycle import test_android_formal_raw_reference as formal
from tests.server import test_android_fixed_selection_cache as fixed


class AndroidFixedResolverReadTests(unittest.TestCase):
    """Keep real formal readers, resolver identity checks, cache and graph codec."""

    def setUp(self):
        """Restore the public resolver over the existing real disk/Git fixture."""
        self.f = fixed.AndroidFixedSelectionCacheTests()
        self.f.fixed_storage = getattr(self,'fixed_storage',None)
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.resolver,self.store = self.f.resolver,self.f.store
        self.resolver.resolve = MethodType(MergeRequestCoverageResolver.resolve,self.resolver)
        self.resolver.gitlab_client.fetch = lambda *a,**kw:SimpleNamespace(
            project='ExampleApp',iid=18,web_url=self.f.url,**self.f.diff)
        self.resolver.gitlab_client.fetch_latest_version = lambda *a:dict(id='123',diff=self.f.diff)
        self.resolver.coverage_store.find_cycle_by_merge_request = lambda *a:dict(id=self.f.disk.cycle)
        self.resolver.coverage_store.get_cycle = lambda *a:dict(id=self.f.disk.cycle,mr_url=self.f.url)
        build_reader = self.resolver.coverage_store.get_build
        self.resolver.coverage_store.get_build = lambda key:dict(build_reader(key),
            merge_base_sha=self.f.diff['base_sha'],target_sha_at_build=self.f.diff['start_sha'])
        state = dict(self.store.state_store.get_state(self.f.disk.cycle),status='succeeded')
        self.resolver.analysis_state_store = SimpleNamespace(get_state=lambda *a:dict(state))

    def fixed_directory(self, raw):
        """Locate a test role by trusted identity, without scanning its contents."""
        import json
        from ioscoverage.storage.android_fixed_contract import object_directory
        inputs = json.loads((raw/'inputs.json').read_bytes())
        return object_directory(self.store,inputs) if 'fixed_storage' in inputs else raw

    def resolve(self, version='123'):
        """Use the public schema-2 entry, including the real schema-1 identity flow."""
        return self.resolver.resolve_presentation(self.f.url,version)

    def test_hot_entrypoints_skip_graph_but_direct_reports_and_files_validate(self):
        """Cold scans once inside ownership; warm concurrent polls reuse frozen data."""
        rows = structure_storage.rows
        observations = []

        def observed(path,**kwargs):
            """Count the real graph codec and its actual Future/slot ownership."""
            observations.append((self.resolver._projection_slots._value,
                                 len(self.resolver._projection_pending)))
            yield from rows(path,**kwargs)

        with patch.object(structure_storage,'rows',observed):
            first = self.resolve()
            detail = self.f.detail(first)
            self.assertEqual(observations,[(1,1)])
            self.assertEqual(self.resolve(),first)
            cycle = self.resolver.resolve_cycle_presentation(self.f.disk.cycle)
            self.assertEqual(cycle['presentation_id'],first['presentation_id'])
            with ThreadPoolExecutor(max_workers=4) as pool:
                results = list(pool.map(lambda _:self.resolve(),range(4)))
            self.assertTrue(all(r==first for r in results))
            self.assertEqual(observations,[(1,1)])
            self.assertEqual(self.f.detail(first),detail)
            self.store.get_report(self.f.disk.cycle)
            self.store.get_file(self.f.disk.cycle,detail['file']['file_id'])
            self.resolver.resolve(self.f.url)
            self.assertEqual(observations[1:],[(2,0)]*3)

    def test_concurrent_cold_refreshes_share_the_existing_future(self):
        """Four identical real requests cause one graph pass, with no extra owner."""
        started,release,joined = threading.Event(),threading.Event(),threading.Event()
        rows,result = structure_storage.rows,Future.result
        calls = []

        def held(path,**kwargs):
            """Hold the owner at graph verification until another request joins."""
            calls.append(path)
            started.set()
            if not release.wait(8):
                raise RuntimeError('graph verification gate timed out')
            yield from rows(path,**kwargs)

        def waited(future,*args,**kwargs):
            """Observe resolver waiters without counting executor result waits."""
            with self.resolver._presentation_lock:
                if future in self.resolver._projection_pending.values():
                    joined.set()
            return result(future,*args,**kwargs)

        with patch.object(structure_storage,'rows',held),patch.object(Future,'result',waited), \
                ThreadPoolExecutor(max_workers=4) as pool:
            try:
                first = pool.submit(self.resolve)
                self.assertTrue(started.wait(5))
                others = [pool.submit(self.resolve) for _ in range(3)]
                self.assertTrue(joined.wait(5))
                self.assertEqual(len(calls),1)
            finally:
                release.set()
            expected = first.result(8)
            self.assertTrue(all(f.result(8)==expected for f in others))
        self.assertEqual(len(calls),1)
        self.assertFalse(self.resolver._projection_pending)

    def test_different_cold_inputs_share_the_existing_two_slots(self):
        """Different page versions cannot run more than two fixed graph passes."""
        rows = structure_storage.rows
        release,two_active = threading.Event(),threading.Event()
        lock = threading.Lock()
        active,peak,calls = 0,0,0

        def held(path,**kwargs):
            """Measure concurrent graph work while holding both permitted owners."""
            nonlocal active,peak,calls
            with lock:
                active += 1
                calls += 1
                peak = max(peak,active)
                if active==2:
                    two_active.set()
            try:
                if not release.wait(8):
                    raise RuntimeError('cold slot gate timed out')
                yield from rows(path,**kwargs)
            finally:
                with lock:
                    active -= 1

        with patch.object(structure_storage,'rows',held),ThreadPoolExecutor(max_workers=4) as pool:
            try:
                pending = [pool.submit(self.resolve,str(v)) for v in range(123,127)]
                self.assertTrue(two_active.wait(5))
                with lock:
                    self.assertEqual(active,2)
                    self.assertEqual(calls,2)
            finally:
                release.set()
            for f in pending:
                f.result(8)
        self.assertEqual((calls,peak,active),(4,2,0))
        self.assertFalse(self.resolver._projection_pending)

    def test_damage_rejects_direct_and_cold_reads_without_rewriting_issued_details(self):
        """A warm view is frozen; it cannot authorize a new damaged formal read."""
        first = self.resolve()
        detail = self.f.detail(first)
        graph = self.fixed_directory(self.f.disk.new)/('engine/method-structure.tsv.gz' if getattr(self,'fixed_storage',None) else 'engine/method-structure.tsv')
        saved = graph.read_bytes()
        for damage in ('missing','corrupt'):
            with self.subTest(damage=damage):
                graph.unlink()
                if damage=='corrupt':
                    graph.write_bytes(b'x'*len(saved))
                self.assertEqual(self.resolve(),first)
                self.assertEqual(self.f.detail(first),detail)
                for read in (lambda:self.store.get_report(self.f.disk.cycle),
                             lambda:self.store.get_file(self.f.disk.cycle,detail['file']['file_id']),
                             lambda:self.resolve('124')):
                    with self.assertRaises(CoverageReportError):
                        read()
                self.assertFalse(self.resolver._projection_pending)
                if graph.exists():
                    graph.unlink()
                graph.write_bytes(saved)
        recovered = self.resolve('124')
        self.assertEqual(self.f.detail(recovered)['lines'],detail['lines'])
        self.assertEqual(self.f.detail(first),detail)

    def test_retry_and_eviction_repeat_validation_without_a_separate_proof_cache(self):
        """Timed retries and evicted inputs revalidate while issued details stay fixed."""
        clock = [0]
        with patch('ioscoverage.server.mr_coverage_resolver.time.monotonic',side_effect=lambda:clock[0]), \
                patch.object(structure_storage,'rows',wraps=structure_storage.rows) as graph:
            with patch.object(android_selection,'validate',side_effect=OSError('temporary proof failure')):
                degraded = self.resolve()
            detail = self.f.detail(degraded)
            self.assertEqual(graph.call_count,1)
            self.assertEqual(self.resolve(),degraded)
            self.assertEqual(graph.call_count,1)
            clock[0] = 16
            recovered = self.resolve()
            self.assertEqual(graph.call_count,2)
            self.assertEqual(self.f.detail(degraded),detail)
            for version in range(124,132):
                self.resolve(str(version))
            self.assertNotIn(recovered['presentation_id'],self.resolver._presentations)
            before = graph.call_count
            self.resolve()
            self.assertEqual(graph.call_count,before+1)

    def test_changed_bound_completion_invalidates_a_warm_view(self):
        """Discovery identity changes cannot silently reuse an incompatible dependency."""
        first = self.resolve()
        detail = self.f.detail(first)
        marker = self.f.disk.new/'complete.json'
        saved = marker.read_bytes()
        marker.write_bytes(saved+b'\n')
        with self.assertRaises(CoverageReportError):
            self.resolve()
        self.assertEqual(self.f.detail(first),detail)
        marker.write_bytes(saved)
        self.assertEqual(self.resolve(),first)

    def test_gzip_graph_uses_the_same_cold_owner_and_rejects_damage(self):
        """Exercise actual gzip decoding through public reads, not a graph substitute."""
        import json
        from ioscoverage.storage.android_formal_contract import FIXED_FORMAT

        inputs = dict(json.loads((self.f.disk.new/'inputs.json').read_bytes()),
                      structure_storage=structure_storage.FORMAT)
        packed = self.f.disk.publish(inputs)
        publisher = formal.AndroidFormalRawReferenceTests()
        publisher.f,publisher.store,publisher.formal_format = self.f.disk,self.store,FIXED_FORMAT
        directory,_ = publisher.formal(packed)
        state = dict(publisher.state(directory),cycle_id=self.f.disk.cycle,status='succeeded')
        self.store.state_store = _FixedAnalysisState(state)
        self.resolver.analysis_state_store = SimpleNamespace(get_state=lambda *a:dict(state))
        with patch.object(structure_storage,'rows',wraps=structure_storage.rows) as graph:
            first = self.resolve()
            self.assertEqual(graph.call_count,1)
            self.assertEqual(self.resolve(),first)
            self.assertEqual(graph.call_count,1)
            self.store.get_report(self.f.disk.cycle)
            self.assertEqual(graph.call_count,2)
            path = self.fixed_directory(packed)/'engine/method-structure.tsv.gz'
            path.write_bytes(path.read_bytes()[:-1])
            with self.assertRaises(CoverageReportError):
                self.resolve('124')
            with self.assertRaises(CoverageReportError):
                self.store.get_report(self.f.disk.cycle)
            self.assertEqual(self.resolve(),first)
