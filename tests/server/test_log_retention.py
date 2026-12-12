"""Both production log streams roll over without closing the writing process."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ioscoverage.server.log_retention import (
    BUCKET_SECONDS, EXPIRY_MARGIN_SECONDS, LOG_RETENTION_SECONDS,
    LogRetention, activate,
)


class LogRetentionTests(unittest.TestCase):
    def test_both_live_streams_switch_and_old_buckets_expire_after_restart(self):
        """Exercise the real watched file handler and inherited stdout/stderr descriptors."""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "server.log").write_text("legacy data")
            start = 1_800_000_000
            program = """
import os, sys
from pathlib import Path
from ioscoverage.server.log_retention import LogRetention, BUCKET_SECONDS
from ioscoverage.server.logging import configure_logging, write_log
root = Path(sys.argv[1])
now = [int(sys.argv[2])]
logs = LogRetention(root, capture_console=True, clock=lambda: now[0])
with logs:
    logger = configure_logging(logs.directory / 'server.log')
    logs.start(logger)
    write_log(logger, 'first_event')
    print('first_console', flush=True)
    handler = logs._file_handler
    original = os.fstat(handler.stream.fileno())
    now[0] += BUCKET_SECONDS
    logs.advance()
    assert not os.path.samestat(original, os.fstat(handler.stream.fileno()))
    write_log(logger, 'second_event')
    print('second_console', flush=True)
"""
            subprocess.run([sys.executable, "-c", program, str(root), str(start)], check=True, timeout=10)
            directory = root / "retained"
            expected = {"server.log": ("first_event", "second_event"),
                        "server-console.log": ("first_console", "second_console")}
            for name, (before, after) in expected.items():
                self.assertIn(before, (directory / f"{name}.{start}").read_text())
                active = (directory / name).read_text()
                self.assertIn(after, active)
                self.assertNotIn(before, active)
            due = start + LOG_RETENTION_SECONDS - EXPIRY_MARGIN_SECONDS
            owner = LogRetention(root, capture_console=False, clock=lambda: due - 1)
            owner.advance()
            self.assertTrue((directory / f"server.log.{start}").is_file())
            LogRetention(root, capture_console=False, clock=lambda: due).advance()
            for name in expected:
                self.assertFalse((directory / f"{name}.{start}").exists())
                self.assertTrue((directory / f"{name}.{start + BUCKET_SECONDS}").is_file())
            self.assertEqual((root / "server.log").read_text(), "legacy data")

    def test_failed_console_rollover_expires_both_streams_and_switches_to_fallback(self):
        """Exercise real descriptors and an overdue sweep after a backward wall step."""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            start = 1_800_000_000
            program = """
import os, sys
from pathlib import Path
from ioscoverage.server.log_retention import LogRetention, LOG_RETENTION_SECONDS
from ioscoverage.server.logging import configure_logging, write_log
start = int(sys.argv[2])
wall = [start]
tick = [0]
logs = LogRetention(Path(sys.argv[1]), capture_console=True,
                    clock=lambda: wall[0], monotonic=lambda: tick[0])
with logs:
    logger = configure_logging(logs.directory / 'server.log')
    logs.start(logger)
    old = os.fstat(1)
    write_log(logger, 'before_failure')
    # One missed maintenance tick and a 30-minute backward adjustment.
    tick[0] = LOG_RETENTION_SECONDS + 2
    wall[0] = start + tick[0] - 1800
    (logs.directory / f'server-console.log.{start + LOG_RETENTION_SECONDS}').mkdir()
    logs.advance()
    assert not os.path.samestat(old, os.fstat(1))
    print('fallback_stdout', flush=True)
    print('fallback_stderr', file=sys.stderr, flush=True)
    write_log(logger, 'after_failure')
"""
            subprocess.run([sys.executable, "-c", program, str(root), str(start)], check=True, timeout=10)
            directory = root / "retained"
            self.assertFalse((directory / f"server.log.{start}").exists())
            self.assertFalse((directory / f"server-console.log.{start}").exists())
            console = (directory / "server-console.log").read_text()
            self.assertIn("fallback_stdout", console)
            self.assertIn("fallback_stderr", console)
            self.assertIn("after_failure", (directory / "server.log").read_text())

    def test_flush_enospc_releases_expired_structured_descriptor(self):
        """A failed flush on the old stream cannot prevent switching or detaching."""
        program = """
import errno, os, sys
from pathlib import Path
from unittest.mock import patch
from ioscoverage.server.log_retention import LogRetention, LOG_RETENTION_SECONDS
from ioscoverage.server.logging import configure_logging, write_log

start = 1_800_000_000
now = [start]
logs = LogRetention(Path(sys.argv[1]), capture_console=False, clock=lambda: now[0])
with logs:
    logger = configure_logging(logs.directory / 'server.log')
    logs.start(logger)
    write_log(logger, 'first_event')
    handler = logs._file_handler
    old = handler.stream
    old_fd = old.fileno()
    original = os.fstat(old_fd)
    now[0] += LOG_RETENTION_SECONDS
    with patch.object(old, 'flush', side_effect=OSError(errno.ENOSPC, 'fixture out of space')), \
         patch.object(handler, 'flush', side_effect=OSError(errno.ENOSPC, 'fixture out of space')), \
         patch('ioscoverage.server.log_retention.syslog.syslog') as warn:
        if sys.argv[2] == 'unavailable':
            with patch('ioscoverage.server.log_retention.activate', side_effect=OSError(errno.ENOSPC, 'no bucket')):
                logs.advance()
        else:
            logs.advance()
        assert warn.called
        assert old.closed
        try:
            current = os.fstat(old_fd)
        except OSError as error:
            assert error.errno == errno.EBADF
        else:
            assert not os.path.samestat(current, original)
        assert not (logs.directory / f'server.log.{start}').exists()
    logs.advance()
    write_log(logger, 'new_event')
    assert not os.path.samestat(os.fstat(handler.stream.fileno()), original)
    assert 'new_event' in (logs.directory / 'server.log').read_text()
"""
        for scenario in ("writable", "unavailable"):
            with self.subTest(scenario=scenario), tempfile.TemporaryDirectory() as temporary:
                subprocess.run([sys.executable, "-c", program, temporary, scenario],
                               check=True, timeout=10)

    def test_restart_expires_the_pending_hard_link_with_its_bucket(self):
        """A killed publisher cannot leave a second name for an expired inode."""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            start = 1_800_000_000
            directory = root / "retained"
            directory.mkdir()
            segment = directory / f"server.log.{start}"
            segment.write_text("retained inode")
            pending = directory / (".active-" + "a" * 32)
            os.link(segment, pending)
            unknown = directory / (".active-" + "b" * 32)
            unknown.write_text("unrelated")
            with LogRetention(root, capture_console=False, clock=lambda: start + LOG_RETENTION_SECONDS):
                self.assertFalse(segment.exists())
                self.assertFalse(pending.exists())
                self.assertEqual(unknown.read_text(), "unrelated")

    def test_segment_never_follows_a_symlink(self):
        """A malformed segment leaves the referenced external file intact."""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            target = root / "elsewhere"
            target.write_text("untouched")
            (root / "server.log.1800000000").symlink_to(target)
            with self.assertRaises(OSError):
                os.close(activate(root, "server.log", 1_800_000_000))
            self.assertEqual(target.read_text(), "untouched")
