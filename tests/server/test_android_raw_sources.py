"""Source-table policy preserves the existing complete server boundaries."""

from ioscoverage.storage import android_raw
from tests.server import test_android_raw_table as parent


class AndroidRawSourceResolverTests(parent.AndroidRawTableResolverTests):
    """Run the real disk/Git and consumer checks under the source-table policy."""

    raw_storage = android_raw.SOURCE_FORMAT
