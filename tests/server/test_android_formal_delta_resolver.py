"""Compact formal validation stays inside the existing real resolver owners."""

from unittest.mock import patch

from ioscoverage.storage import android_formal_evidence as codec
from ioscoverage.storage.reports import CoverageReportError
from tests.server import test_android_graph_reuse_resolver as shared
from tests.lifecycle import test_android_formal_raw_reference as publisher


class AndroidFormalDeltaResolverTests(shared.AndroidGraphReuseResolverTests):
    """Repeat cold/hot/Future/two-slot/retry/eviction and fallback checks."""

    def setUp(self):
        """Use the existing disk/Git harness with the actual new proof publisher."""
        original = publisher.AndroidFormalRawReferenceTests.formal
        def compact(owner,*args,**kwargs):
            owner.formal_format = codec.FORMAT
            return original(owner,*args,**kwargs)
        self.addCleanup(patch.stopall)
        patch.object(publisher.AndroidFormalRawReferenceTests,'formal',compact).start()
        super().setUp()

    def test_overlay_decode_has_the_same_cold_owner_and_no_warm_work(self):
        """Count actual whole-proof validation, not a selection proxy."""
        validate = codec.validate
        owners = []
        def observed(*args,**kwargs):
            owners.append((self.resolver._projection_slots._value,len(self.resolver._projection_pending)))
            return validate(*args,**kwargs)
        with patch.object(codec,'validate',observed):
            first = self.resolve()
            self.assertEqual(owners,[(1,1)])
            self.assertEqual(self.resolve(),first)
            self.assertEqual(owners,[(1,1)])
            self.store.get_report(self.f.disk.cycle)
            self.assertEqual(owners[-1],(2,0))

    def test_overlay_failure_releases_future_and_preserves_issued_details(self):
        """Codec failure retries the same cold key without poisoning frozen views."""
        with patch.object(codec,'validate',side_effect=ValueError('injected overlay failure')):
            with self.assertRaises(CoverageReportError):self.resolve()
        self.assertFalse(self.resolver._projection_pending)
        self.assertEqual(self.resolver._projection_slots._value,2)
        healthy = self.resolve()
        detail = self.f.detail(healthy)
        with patch.object(codec,'validate',side_effect=ValueError('injected next cold failure')):
            with self.assertRaises(CoverageReportError):self.resolve('124')
            self.assertEqual(self.f.detail(healthy),detail)
            self.assertEqual(self.resolve(),healthy)
        self.assertFalse(self.resolver._projection_pending)
