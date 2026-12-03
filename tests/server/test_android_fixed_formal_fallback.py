"""Unavailable candidate discovery differs from lost physical fixed dependencies."""

from ioscoverage.storage.android_formal_contract import FIXED_FORMAT
from tests.server import test_android_external_raw_fallback as raw


class AndroidFixedFormalFallbackTests(raw.AndroidExternalRawFallbackTests):
    """Use the actual resolver with the new completion-protected fixed owner."""

    formal_format = FIXED_FORMAT
