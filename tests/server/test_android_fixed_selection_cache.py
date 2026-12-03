"""Fixed-reference formal shares existing Future/retry and offline proof ownership."""

from types import MethodType

from ioscoverage.lifecycle.cleanup import _FixedAnalysisState
from ioscoverage.storage.android_formal_contract import FIXED_FORMAT
from ioscoverage.storage.reports import CoverageReportStore,CoverageReportError
from tests.lifecycle import test_android_formal_raw_reference as formal
from tests.server import test_android_consumed_selection_cache as consumed


class AndroidFixedSelectionCacheTests(consumed.AndroidConsumedSelectionCacheTests):
    """Use a real formal completion and exact fixed dependency beside raw selection."""

    def setUp(self):
        """Keep the existing Git/duplicate fixture and publish its exact formal keeper."""
        super().setUp()
        publisher = formal.AndroidFormalRawReferenceTests()
        publisher.f,publisher.store,publisher.formal_format = self.disk,self.store,FIXED_FORMAT
        directory,_ = publisher.formal(self.disk.new)
        self.store.state_store = _FixedAnalysisState(dict(publisher.state(directory),cycle_id=self.disk.cycle))
        self.store.get_report = MethodType(CoverageReportStore.get_report,self.store)
        self.store.get_mr_report_reference = MethodType(CoverageReportStore.get_mr_report_reference,self.store)
        self.store.get_mr_report_snapshot = MethodType(CoverageReportStore.get_mr_report_snapshot,self.store)
        self.report = self.store.get_report(self.disk.cycle)

    def test_evidence_corruption_recovers_without_rebinding_issued_snapshots(self):
        """A lost bound fixed role rejects formal; issued immutable details survive."""
        healthy = self.resolve()
        detail = self.detail(healthy)
        graph = self.disk.new/'engine/method-structure.tsv'
        saved = graph.read_bytes()
        for damage in ('missing','corrupt'):
            graph.unlink()
            if damage == 'corrupt':graph.write_bytes(b'damaged')
            with self.subTest(damage=damage),self.assertRaises(CoverageReportError):
                self.store.get_report(self.disk.cycle)
            self.assertEqual(self.detail(healthy),detail)
            if graph.exists():graph.unlink()
            graph.write_bytes(saved)
        self.assertEqual(self.detail(self.resolve())['lines'],detail['lines'])
