"""Raw coordinate planning and reduction stay inside the existing cold owner."""

import unittest
from types import MethodType
from unittest.mock import patch

from ioscoverage.analysis.mr_presentation import MergeRequestPresentation
from ioscoverage.storage import android_evidence
from ioscoverage.storage.reports import CoverageReportStore
from tests.server import test_android_shared_fixed_resolver as shared


class AndroidRawResidencyOwnerTests(unittest.TestCase):
    def test_scope_and_load_share_one_owner_and_hot_reads_add_neither(self):
        """Actual discovery/key, Future, two-slot ownership and issued details remain."""
        f = shared.AndroidSharedFixedResolverTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        f.store.get_mr_evidence_references = MethodType(CoverageReportStore.get_mr_evidence_references,f.store)
        observations = []
        scope,load = MergeRequestPresentation.android_raw_coordinates,android_evidence.load

        def planned(presenter,*args,**kwargs):
            """Observe the real cache owner before any raw decode."""
            observations.append(('scope',f.resolver._projection_slots._value,len(f.resolver._projection_pending)))
            return scope(presenter,*args,**kwargs)

        def loaded(*args,**kwargs):
            """Retain the analysis scope while using every real storage check."""
            observations.append(('load',f.resolver._projection_slots._value,len(f.resolver._projection_pending)))
            self.assertIsNotNone(kwargs['line_coordinates'])
            return load(*args,**kwargs)

        with patch.object(MergeRequestPresentation,'android_raw_coordinates',planned),patch.object(android_evidence,'load',loaded):
            first = f.resolve()
            detail = f.f.detail(first)
            self.assertEqual(observations,[('scope',1,1),('load',1,1)])
            self.assertEqual(f.resolve(),first)
            self.assertEqual(f.f.detail(first),detail)
            self.assertEqual(len(observations),2)
            f.resolve('124')
            self.assertEqual(observations[2:],[('scope',1,1),('load',1,1)])
