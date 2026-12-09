"""Source-table policy preserves the existing complete lifecycle boundaries."""

from ioscoverage.storage import android_raw
from tests.lifecycle import test_android_raw_table as parent


class AndroidRawSourceLifecycleTests(parent.AndroidRawTableLifecycleTests):
    """Run the real disk/Git and consumer checks under the source-table policy."""

    raw_storage = android_raw.SOURCE_FORMAT
