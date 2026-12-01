"""Versioned storage for helper method structures, confined to one result directory."""

import gzip
import hashlib
import json
import os
import re

from .publication import write

FORMAT = 'android-method-structure-gzip/1'
MAX_LOGICAL_BYTES = 8 * 1024**3
MAX_ROW_BYTES = 16 * 1024**2
CHUNK_BYTES = 1024**2


def compress(path):
    """Replace only a private staged structure with deterministic, fsynced gzip.

    The completion publisher later binds the physical gzip and descriptor bytes.
    The descriptor binds the exact original UTF-8 TSV bytes, including newlines.
    A failure leaves the unpublished staging tree and all accepted inputs intact.
    """
    packed = path.with_suffix(path.suffix + '.gz')
    descriptor = path.with_suffix(path.suffix + '.storage.json')
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_LOGICAL_BYTES:
        raise ValueError('unsafe or oversized method structure')
    digest, size, tail = hashlib.sha256(), 0, 0
    with path.open('rb') as source, packed.open('xb') as output:
        with gzip.GzipFile(filename='', fileobj=output, mode='wb', compresslevel=1, mtime=0) as encoded:
            for chunk in iter(lambda: source.read(CHUNK_BYTES), b''):
                size += len(chunk)
                if size > MAX_LOGICAL_BYTES:
                    raise ValueError('oversized method structure')
                fragments = chunk.split(b'\n')
                if len(fragments) == 1:
                    tail += len(chunk)
                    longest = tail
                else:
                    longest = max(tail + len(fragments[0]) + 1,
                                  max((len(part) + 1 for part in fragments[1:-1]), default=0))
                    tail = len(fragments[-1])
                if max(longest, tail) > MAX_ROW_BYTES:
                    raise ValueError('oversized method structure row')
                digest.update(chunk)
                encoded.write(chunk)
        output.flush()
        os.fsync(output.fileno())
    write(descriptor, dict(schema_version=1, format=FORMAT,
                           logical_size=size, logical_sha256=digest.hexdigest()))
    path.unlink()


def rows(path):
    """Read legacy TSV or verify the entire compressed logical stream before use.

    Callers must exhaust this iterator before accepting a decoded graph. Result
    completion verification remains responsible for physical output integrity.
    Fixed sibling names never resolve an arbitrary object or another Build.
    """
    packed = path.with_suffix(path.suffix + '.gz')
    descriptor = path.with_suffix(path.suffix + '.storage.json')
    if path.exists() or path.is_symlink():
        if path.is_symlink() or not path.is_file() or packed.exists() or packed.is_symlink() or descriptor.exists() or descriptor.is_symlink():
            raise ValueError('ambiguous or unsafe method structure')
        with path.open(encoding='utf-8') as stream:
            yield from stream
        return
    if (packed.is_symlink() or not packed.is_file() or descriptor.is_symlink()
            or not descriptor.is_file() or descriptor.stat().st_size > 4096):
        raise ValueError('compressed method structure is missing or unsafe')
    metadata = json.loads(descriptor.read_bytes())
    if (not isinstance(metadata, dict)
            or set(metadata) != {'schema_version', 'format', 'logical_size', 'logical_sha256'}
            or type(metadata['schema_version']) is not int or metadata['schema_version'] != 1
            or metadata['format'] != FORMAT
            or type(metadata['logical_size']) is not int
            or not 0 <= metadata['logical_size'] <= MAX_LOGICAL_BYTES
            or not isinstance(metadata['logical_sha256'], str)
            or not re.fullmatch('[0-9a-f]{64}', metadata['logical_sha256'])):
        raise ValueError('invalid method structure storage descriptor')
    digest, size = hashlib.sha256(), 0
    with gzip.open(packed, 'rb') as stream:
        while True:
            raw = stream.readline(min(MAX_ROW_BYTES, metadata['logical_size'] - size) + 1)
            if not raw:
                break
            size += len(raw)
            if size > metadata['logical_size'] or len(raw) > MAX_ROW_BYTES:
                raise ValueError('method structure exceeds declared bounds')
            digest.update(raw)
            yield raw.decode('utf-8').replace('\r\n', '\n')
    if size != metadata['logical_size'] or digest.hexdigest() != metadata['logical_sha256']:
        raise ValueError('method structure logical bytes differ')
