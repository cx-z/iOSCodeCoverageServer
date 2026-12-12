"""Copy-on-write persistence for newly generated fixed gzip bytes on macOS."""

import ctypes
import errno
import os
import re
import stat
import sys
import tempfile
from pathlib import Path

from ioscoverage.storage.reports import CoverageReportError
from .publication import file_identity

GZIP_ROLE = 'engine/method-structure.tsv.gz'
DESCRIPTOR_ROLE = 'engine/method-structure.tsv.storage.json'
_UNSUPPORTED = {errno.ENOSYS, errno.ENOTSUP, errno.EOPNOTSUPP, errno.EXDEV}
_UNAVAILABLE_DONOR = {errno.ENOENT, errno.ENOTDIR, errno.ELOOP, errno.EACCES,
                      errno.EPERM, errno.ESTALE}


def _clone_file(source, target):
    """Request a distinct inode with copy-on-write storage, or report no support."""
    try:
        clone = ctypes.CDLL(None, use_errno=True).fclonefileat
    except AttributeError:
        return False
    clone.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    clone.restype = ctypes.c_int
    source_fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        if not stat.S_ISREG(os.fstat(source_fd).st_mode):
            raise ValueError('Android graph clone source is not a regular file')
        target_fd = os.open(target.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            # CLONE_NOOWNERCOPY from sys/clonefile.h.
            if clone(source_fd, target_fd, os.fsencode(target.name), 0x0002) == 0:
                return True
            error = ctypes.get_errno()
            if error in _UNSUPPORTED:
                return False
            raise OSError(error, os.strerror(error), source)
        finally:
            os.close(target_fd)
    finally:
        os.close(source_fd)


def _try_donor(source, graph, expected):
    """Keep the fresh gzip until a private clone matches its exact physical identity."""
    try:
        if source.parent.is_symlink() or not stat.S_ISREG(source.lstat().st_mode):
            return 'candidate_rejected'
    except OSError as error:
        if error.errno not in _UNAVAILABLE_DONOR:
            raise
        return 'candidate_rejected'

    with tempfile.TemporaryDirectory(prefix='.graph-clone-', dir=graph.parent) as private:
        target = Path(private) / graph.name
        try:
            cloned = _clone_file(source, target)
        except ValueError:
            return 'candidate_rejected'
        except OSError as error:
            if error.errno not in _UNAVAILABLE_DONOR:
                raise
            return 'candidate_rejected'
        if not cloned:
            return 'unsupported'
        if file_identity(target) != expected:
            return 'candidate_rejected'
        # The donor may come from an older producer with a different umask.
        target.chmod(stat.S_IMODE(graph.stat().st_mode))
        target.replace(graph)
    return 'hit'


def clone_matching_graph(store, owner, staging, expected, diagnostics):
    """Try same-Build donors inside the worker's private staging.

    The caller still exhausts the selected gzip and fresh descriptor against
    their physical and logical identities before publication.
    """
    diagnostics.update(outcome='failure', rejected_candidates=0)
    if sys.platform != 'darwin':
        diagnostics['outcome'] = 'unsupported'
        return
    try:
        siblings = sorted(owner.iterdir())
    except FileNotFoundError:
        diagnostics['outcome'] = 'no_candidate'
        return
    for sibling in siblings:
        if (not re.fullmatch(r'[0-9a-f]{64}', sibling.name) or sibling.is_symlink()
                or not sibling.is_dir()):
            continue
        marker = sibling / 'complete.json'
        try:
            complete = store._load_json(marker)
        except (CoverageReportError, OSError, ValueError):
            continue
        outputs = complete.get('outputs')
        if (complete.get('status') != 'complete' or complete.get('fixed_input_sha256') != sibling.name
                or type(complete.get('schema_version')) is not int or complete['schema_version'] != 1
                or not isinstance(outputs, dict) or outputs.get(GZIP_ROLE) != expected):
            continue
        outcome = _try_donor(sibling / GZIP_ROLE, staging / GZIP_ROLE, expected)
        if outcome == 'candidate_rejected':
            diagnostics['rejected_candidates'] += 1
            continue
        diagnostics['outcome'] = outcome
        return
    diagnostics['outcome'] = 'candidate_fallback' if diagnostics['rejected_candidates'] else 'no_candidate'
