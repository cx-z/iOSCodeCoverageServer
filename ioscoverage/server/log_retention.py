"""Time-bucketed storage for the structured and background console log streams."""

import logging
import os
import re
import stat
import syslog
import threading
import time
import uuid
from pathlib import Path


CONSOLE_CAPTURE_ENV = "IOS_COVERAGE_CAPTURE_CONSOLE"
LOG_RETENTION_SECONDS = 72 * 60 * 60
BUCKET_SECONDS = 15 * 60
EXPIRY_MARGIN_SECONDS = 60
_LOG_NAMES = ("server.log", "server-console.log")
_BUCKET = re.compile(r"(server\.log|server-console\.log)\.([1-9][0-9]{0,11})(?:\.fallback-[0-9a-f]{32})?")
_PENDING = re.compile(r"\.active-(?:.+\.)?[0-9a-f]{32}")


def retained_log_dir(logs_dir: Path) -> Path:
    """Keeps the managed streams in a dedicated directory."""
    directory = logs_dir / "retained"
    if logs_dir.is_symlink() or directory.is_symlink():
        raise ValueError("unsafe retained log directory")
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    return directory


def _open_regular(path: Path) -> int:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        os.close(fd)
        raise ValueError("unsafe retained log file")
    return fd


def open_bucket(directory: Path, name: str, now: float, *, fallback=False):
    """Opens the exact bucket before any alias or writer changes."""
    if name not in _LOG_NAMES:
        raise ValueError("unsupported retained log stream")
    begin = int(now) // BUCKET_SECONDS * BUCKET_SECONDS
    suffix = ".fallback-" + uuid.uuid4().hex if fallback else ""
    segment = directory / f"{name}.{begin}{suffix}"
    return segment, _open_regular(segment)


def publish_alias(segment: Path, fd: int, name: str, *, preflight=False) -> None:
    """Checks the alias and link operation before publishing the bucket inode."""
    active = segment.parent / name
    opened = os.fstat(fd)
    if not os.path.samestat(segment.lstat(), opened):
        raise ValueError("retained log segment changed")
    try:
        previous = active.lstat()
    except FileNotFoundError:
        previous = None
    if previous is not None:
        if not stat.S_ISREG(previous.st_mode):
            raise ValueError("unsafe retained log path")
        if preflight:
            os.close(_open_regular(active))
        if os.path.samestat(previous, opened):
            return
    pending = segment.parent / f".active-{segment.name}.{uuid.uuid4().hex}"
    os.link(segment, pending, follow_symlinks=False)
    try:
        if not os.path.samestat(pending.lstat(), opened):
            raise ValueError("retained log link changed")
        if not preflight:
            os.replace(pending, active)
    finally:
        pending.unlink(missing_ok=True)


def activate(directory: Path, name: str, now: float, *, fallback=False) -> int:
    """Returns an append descriptor and refreshes the readable active alias."""
    segment, fd = open_bucket(directory, name, now, fallback=fallback)
    try:
        publish_alias(segment, fd, name)
    except BaseException:
        os.close(fd)
        raise
    return fd


class LogRetention:
    """Owns rollover, writer descriptors and expiry for one server lifetime."""

    def __init__(self, logs_dir: Path, *, capture_console: bool, clock=time.time,
                 monotonic=time.monotonic):
        self.directory = retained_log_dir(logs_dir)
        self.capture_console = capture_console
        self.clock = clock
        self.monotonic = monotonic
        self._last_time = None
        self._last_tick = None
        self._writer_buckets = {}
        self._file_handler = None
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="server-log-retention", daemon=True)

    def __enter__(self):
        self.advance()
        expected = {"structured", 1, 2} if self.capture_console else {"structured"}
        if not expected <= self._writer_buckets.keys():
            raise OSError("no writable retained log bucket at startup")
        return self

    def start(self, logger) -> None:
        """Attaches the structured writer before maintenance begins."""
        active = str((self.directory / "server.log").absolute())
        self._file_handler = next(handler for handler in logger.handlers
                                  if isinstance(handler, logging.FileHandler) and handler.baseFilename == active)
        self._thread.start()

    def __exit__(self, *_):
        self._stop.set()
        if self._thread.ident is not None:
            self._thread.join()

    def _effective_time(self):
        """Advances expiry during a backward wall-clock adjustment."""
        wall = self.clock()
        tick = self.monotonic()
        if self._last_tick is not None:
            wall = max(wall, self._last_time + max(0, tick - self._last_tick))
        self._last_time, self._last_tick = wall, tick
        return wall

    def _switch(self, writer, fd):
        """Releases the previous inode, including an idle structured writer."""
        if writer != "structured":
            os.dup2(fd, writer)
            return
        if self._file_handler is not None:
            handler = self._file_handler
            stream = os.fdopen(os.dup(fd), "a", encoding="utf-8")
            handler.acquire()
            try:
                previous, handler.stream = handler.stream, stream
                if previous is not None:
                    try:
                        # Closing the owned file stream also closes its descriptor
                        # if flushing buffered bytes fails.
                        previous.close()
                    except OSError:
                        self._warn("server.log", "previous bucket could not be flushed")
            finally:
                handler.release()

    def _roll(self, name, writers, now, bucket, cutoff):
        pending = [writer for writer in writers if self._writer_buckets.get(writer) != bucket]
        if not pending:
            return
        try:
            try:
                fd = activate(self.directory, name, now)
            except (OSError, ValueError):
                self._warn(name, "primary bucket unavailable, switching to a fallback bucket")
                fd = activate(self.directory, name, now, fallback=True)
            try:
                for writer in pending:
                    try:
                        self._switch(writer, fd)
                        self._writer_buckets[writer] = bucket
                    except OSError:
                        self._warn(name, "writer could not switch buckets")
            finally:
                os.close(fd)
        except (OSError, ValueError):
            self._warn(name, "no writable bucket")
        for writer in pending:
            previous = self._writer_buckets.get(writer)
            if previous is not None and previous <= cutoff:
                # No managed file is available. Release the expired file and signal via syslog.
                try:
                    fd = os.open(os.devnull, os.O_WRONLY)
                    try:
                        self._switch(writer, fd)
                        self._writer_buckets.pop(writer, None)
                    finally:
                        os.close(fd)
                except OSError:
                    self._warn(name, "expired writer could not be detached")

    @staticmethod
    def _warn(name, message):
        syslog.syslog(syslog.LOG_WARNING, f"IOSCoveragePlatform {name}: {message}")

    def advance(self) -> None:
        """Rolls each stream independently, then retires expired buckets."""
        now = self._effective_time()
        bucket = int(now) // BUCKET_SECONDS * BUCKET_SECONDS
        cutoff = now - LOG_RETENTION_SECONDS + EXPIRY_MARGIN_SECONDS
        self._roll("server.log", ("structured",), now, bucket, cutoff)
        if self.capture_console:
            self._roll("server-console.log", (1, 2), now, bucket, cutoff)
        self._expire(cutoff)

    def _expire(self, cutoff):
        paths = tuple(self.directory.iterdir())
        segments = {}
        for path in paths:
            match = _BUCKET.fullmatch(path.name)
            if match is None:
                continue
            try:
                info = path.lstat()
                if stat.S_ISREG(info.st_mode):
                    segments[path] = (match, (info.st_dev, info.st_ino))
            except OSError:
                self._warn(match[1], "bucket could not be inspected")
        expired_inodes = {identity for match, identity in segments.values()
                          if int(match[2]) % BUCKET_SECONDS == 0 and int(match[2]) <= cutoff}
        pending_inodes = set()
        for path in paths:
            if not _PENDING.fullmatch(path.name):
                continue
            identity = None
            try:
                info = path.lstat()
                identity = (info.st_dev, info.st_ino)
                if stat.S_ISREG(info.st_mode) and identity in expired_inodes:
                    path.unlink()
            except OSError:
                pending_inodes.add(identity)
                self._warn("retention", "pending alias could not be retired")
        for path, (match, identity) in segments.items():
            start = int(match[2])
            if start % BUCKET_SECONDS or start > cutoff or identity in pending_inodes:
                continue
            try:
                alias = self.directory / match[1]
                try:
                    info = alias.lstat()
                    if stat.S_ISREG(info.st_mode) and (info.st_dev, info.st_ino) == identity:
                        alias.unlink()
                except FileNotFoundError:
                    pass
                path.unlink()
            except OSError:
                self._warn(match[1], "expired bucket could not be retired")

    def _run(self) -> None:
        while not self._stop.wait(15):
            try:
                self.advance()
            except OSError:
                self._warn("retention", "log directory could not be scanned")
