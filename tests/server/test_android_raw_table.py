"""Canonical raw tables preserve existing full lifecycle responsibilities."""

from unittest.mock import patch

from ioscoverage.storage import android_raw
from tests.lifecycle import test_android_independent_cleanup as independent
import tests.server.test_android_formal_delta_resolver as parent


class AndroidRawTableResolverTests(parent.AndroidFormalDeltaResolverTests):
    """Repeat real disk/Git validation with the new input policy and raw codec."""

    def setUp(self):
        """Set policy before any fixture input, fixed object or completion is hashed."""
        original = independent.AndroidIndependentCleanupTests.setUp
        def configured(fixture):
            fixture.raw_storage = getattr(self,'raw_storage',android_raw.FORMAT)
            return original(fixture)
        self.addCleanup(patch.stopall)
        patch.object(independent.AndroidIndependentCleanupTests,'setUp',configured).start()
        super().setUp()

    def test_decode_adds_no_discovery_or_warm_work(self):
        """Discovery never parses tables; warm/issued reads retain frozen contents."""
        with patch.object(android_raw,'load',wraps=android_raw.load) as decoded:
            self.store.get_mr_report_reference(self.f.disk.cycle)
            self.store.get_mr_evidence_references(self.f.disk.cycle,self.f.report)
            self.assertEqual(decoded.call_count,0)
            result = self.resolve()
            self.assertGreater(decoded.call_count,0)
            count = decoded.call_count
            self.assertEqual(self.resolve(),result)
            self.assertEqual(decoded.call_count,count)
