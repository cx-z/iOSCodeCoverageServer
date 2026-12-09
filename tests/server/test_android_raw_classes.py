"""Class-table policy retains complete server responsibilities."""

from ioscoverage.storage import android_raw
from tests.server import test_android_raw_table as parent


class AndroidRawClassServerTests(parent.AndroidRawTableResolverTests):
    """Repeat real disk/Git/consumer proofs under the class-table policy."""

    raw_storage = android_raw.CLASS_FORMAT
