"""Trimmed evidence uses the existing immutable cache/Future and offline guards."""

from ioscoverage.storage.android_independent_contract import INTERMEDIATE_STORAGE
from tests.server import test_android_raw_selection_cache as raw


class AndroidConsumedSelectionCacheTests(raw.AndroidRawSelectionCacheTests):
    """Run the real resolver against nonempty trimmed-policy selection proofs."""

    intermediate_storage = INTERMEDIATE_STORAGE
