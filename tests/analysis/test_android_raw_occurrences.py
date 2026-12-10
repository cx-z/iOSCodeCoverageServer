"""Occurrence raw retains all fsync/completion/rename recovery boundaries."""

from ioscoverage.storage import android_raw
from tests.analysis import test_android_raw_classes as parent


class AndroidRawOccurrencePublicationTests(parent.AndroidRawClassPublicationTests):
    """Run real writer/publication fault injection with the new array policy."""

    raw_storage = android_raw.OCCURRENCE_FORMAT
