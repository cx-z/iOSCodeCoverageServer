"""Compact formal fallback retains raw-complete SHA and strict dependency loss."""

from ioscoverage.storage.android_formal_evidence import FORMAT
from tests.server import test_android_external_raw_fallback as raw


class AndroidDeltaFormalFallbackTests(raw.AndroidExternalRawFallbackTests):
    """Use the actual extension resolver and untouched contracts.js validator."""

    formal_format = FORMAT
