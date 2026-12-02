"""Raw-only evidence keeps the existing cache/Future/retry and offline proof gates."""

import json
from unittest.mock import patch

from ioscoverage.storage.android_independent_contract import FORMAT
from tests.server import test_android_selection_cache as full


class AndroidRawSelectionCacheTests(full.AndroidSelectionCacheTests):
    """Reuse actual resolver/proof cases with completion-valid raw-only results."""

    independent_format = FORMAT

    def test_declared_legacy_contract_does_not_expire_healthy_cache(self):
        """Unlike legacy absence, a missing new-format duty is a retryable failure."""
        marker = self.disk.old/'complete.json'
        completion = json.loads(marker.read_bytes())
        completion['outputs'].pop('source-classification.json')
        (self.disk.old/'source-classification.json').unlink()
        marker.write_text(json.dumps(completion))
        clock = [0]
        with patch('ioscoverage.server.mr_coverage_resolver.time.monotonic',side_effect=lambda:clock[0]), \
                patch.object(self.store,'get_mr_evidence',wraps=self.store.get_mr_evidence) as load:
            first = self.resolve()
            clock[0] = 16
            self.resolve()
            self.assertEqual(load.call_count,2)
        self.assertTrue(self.resolver._presentations[first['presentation_id']][1]['retryable'])
