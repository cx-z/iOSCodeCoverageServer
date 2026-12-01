"""Disk-full boundaries must preserve old success and already persisted inputs."""

import errno
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ioscoverage.analysis.android.publication import publish


class AndroidPublicationFailureTests(unittest.TestCase):
    def test_enospc_before_publication_preserves_old_success_and_raw_input(self):
        """Inject ENOSPC at each pre-rename durability boundary, never fill a disk."""
        for boundary in ("os.fsync", "write", "os.rename"):
            with self.subTest(boundary=boundary), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                raw = root / "payload.exec"
                raw.write_bytes(b"immutable accepted input")
                old = root / "old-success"
                old.mkdir()
                (old / "complete.json").write_bytes(b"previous completion")
                staging = root / "staging"
                staging.mkdir()
                (staging / "summary.json").write_bytes(b"new result")
                destination = root / "new-result"
                with patch("ioscoverage.analysis.android.publication." + boundary,
                           side_effect=OSError(errno.ENOSPC, "injected full disk")):
                    with self.assertRaises(OSError):
                        publish(staging, destination, "cycle_input_set_sha256", "a" * 64)
                self.assertFalse(destination.exists())
                self.assertEqual(raw.read_bytes(), b"immutable accepted input")
                self.assertEqual((old / "complete.json").read_bytes(), b"previous completion")
