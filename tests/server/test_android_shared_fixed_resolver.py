"""Shared fixed dependencies remain under real resolver Future/two-slot ownership."""

from unittest.mock import patch

from ioscoverage.analysis.android import structure_storage
from ioscoverage.storage.android_fixed_contract import FORMAT
from tests.server import test_android_fixed_resolver_reads as fixed


class AndroidSharedFixedResolverTests(fixed.AndroidFixedResolverReadTests):
    """Repeat all real-entry concurrency/retry/frozen-view checks with an object."""

    fixed_storage = FORMAT

    def setUp(self):
        """Isolate formal fallback from online candidate discovery for exact scan counts."""
        super().setUp()
        self.store.get_mr_evidence_references = lambda *args:[]

    def test_gzip_graph_uses_the_same_cold_owner_and_rejects_damage(self):
        """The new fixture already uses gzip; exercise its actual external graph."""
        from ioscoverage.storage.reports import CoverageReportError
        with patch.object(structure_storage,'rows',wraps=structure_storage.rows) as graph:
            first = self.resolve()
            self.assertEqual(graph.call_count,1)
            self.assertEqual(self.resolve(),first)
            self.assertEqual(graph.call_count,1)
            path = self.fixed_directory(self.f.disk.new)/'engine/method-structure.tsv.gz'
            path.write_bytes(path.read_bytes()[:-1])
            with self.assertRaises(CoverageReportError):self.resolve('124')
            with self.assertRaises(CoverageReportError):self.store.get_report(self.f.disk.cycle)
            self.assertEqual(self.resolve(),first)

    def test_full_online_selection_graph_scans_stay_within_cold_owner(self):
        """Count all actual codec work, including selection and evidence loading."""
        from types import MethodType
        from ioscoverage.storage.reports import CoverageReportStore
        self.store.get_mr_evidence_references = MethodType(CoverageReportStore.get_mr_evidence_references,self.store)
        rows = structure_storage.rows
        observations = []
        def observed(path,**kwargs):
            """Every graph scan must have a pending Future and a claimed cold slot."""
            observations.append((self.resolver._projection_slots._value,len(self.resolver._projection_pending)))
            yield from rows(path,**kwargs)
        with patch.object(structure_storage,'rows',observed):
            first = self.resolve()
            self.assertEqual(len(observations),1)
            self.assertTrue(all(slot<2 and pending>0 for slot,pending in observations))
            cold_count = len(observations)
            self.assertEqual(self.resolve(),first)
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=4) as pool:
                self.assertTrue(all(r==first for r in pool.map(lambda _:self.resolve(),range(4))))
            self.assertEqual(len(observations),cold_count)

    def test_changed_bound_completion_invalidates_a_warm_view(self):
        """Full discovery changes identity when the bound independent marker changes."""
        from types import MethodType
        from ioscoverage.storage.reports import CoverageReportStore
        self.store.get_mr_evidence_references = MethodType(CoverageReportStore.get_mr_evidence_references,self.store)
        super().test_changed_bound_completion_invalidates_a_warm_view()

    def test_retry_and_eviction_repeat_validation_without_a_separate_proof_cache(self):
        """Retry reopens the full dependency proof; warm and issued views stay frozen."""
        from types import MethodType
        from ioscoverage.storage.reports import CoverageReportStore
        from ioscoverage.storage import android_selection
        self.store.get_mr_evidence_references = MethodType(CoverageReportStore.get_mr_evidence_references,self.store)
        clock = [0]
        with patch('ioscoverage.server.mr_coverage_resolver.time.monotonic',side_effect=lambda:clock[0]), \
                patch.object(structure_storage,'rows',wraps=structure_storage.rows) as graph:
            with patch.object(android_selection,'validate',side_effect=OSError('temporary proof failure')):
                degraded = self.resolve()
            detail = self.f.detail(degraded)
            count = graph.call_count
            self.assertGreater(count,0)
            self.assertEqual(self.resolve(),degraded)
            self.assertEqual(graph.call_count,count)
            clock[0] = 16
            recovered = self.resolve()
            self.assertGreater(graph.call_count,count)
            self.assertEqual(self.f.detail(degraded),detail)
            for version in range(124,132):self.resolve(str(version))
            self.assertNotIn(recovered['presentation_id'],self.resolver._presentations)
            count = graph.call_count
            self.resolve()
            self.assertGreater(graph.call_count,count)
