"""Real resolver ownership with objects first reused before helper generation."""

from unittest.mock import patch
from tests.server import test_android_shared_fixed_resolver as shared
from tests.lifecycle import test_android_independent_cleanup as independent


class AndroidGraphReuseResolverTests(shared.AndroidSharedFixedResolverTests):
    """Repeat public cold/hot/Future/retry/fallback checks with graph omission."""

    def setUp(self):
        """Publish the later Run-set using the explicit external-graph dependency."""
        publish = independent.AndroidIndependentCleanupTests.publish
        def reused(fixture,*args,**kwargs):
            fixture.reuse_graph = True
            return publish(fixture,*args,**kwargs)
        with patch.object(independent.AndroidIndependentCleanupTests,'publish',reused):
            super().setUp()
