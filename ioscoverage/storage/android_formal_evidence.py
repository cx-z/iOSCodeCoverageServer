"""Lossless formal history overlay over an exactly bound, ordered current raw.

This codec knows only history.inherit's existing transformation: counters and
contributors never change; each missed contributor is attempted in order until
the first failure. A complete successful attempt list supplies the inherited
state and historical_evidence. It is not a general JSON patch format.
"""

import hashlib
import json
import re

from ioscoverage.analysis.android.publication import encoded,identity


FORMAT = 'android-formal-evidence-delta/1'
OUTPUT = 'formal-evidence-delta.json'
LEGACY_OUTPUT = 'formal-line-evidence.json'
_HISTORY = {'historical_evidence','history_resolutions'}
_PROOF_FIELDS = {'policy','proof','build_id','git_sha','input_set_sha256',
    'completion_sha256','mapping_sha256','source_root_id','path','historical_line',
    'historical_path','class_name','method'}


def _path(value):
    """Require the same unaliased repository-relative coordinates as raw."""
    return (isinstance(value,str) and not value.startswith('/') and '\\' not in value
            and all(part not in ('','.','..') for part in value.split('/')))


def _coordinates(rows):
    """Reject conflicting coordinates and formal facts smuggled into raw."""
    seen = set()
    for row in rows:
        if (not isinstance(row,dict) or _HISTORY & row.keys()
                or not isinstance(row.get('source_root_id'),str) or not row['source_root_id']
                or not _path(row.get('path')) or type(row.get('line')) is not int or row['line'] < 1):
            raise ValueError('invalid Android raw overlay coordinate')
        key = row['source_root_id'],row['path'],row['line']
        if key in seen:
            raise ValueError('duplicate Android raw overlay coordinate')
        seen.add(key)


def _inherited(row, attempts, inputs):
    """Reconstruct the exact successful prefix and first rejected attempt."""
    if row['state'] == 'covered' or not isinstance(attempts,list) or not attempts:
        raise ValueError('inapplicable Android formal history overlay')
    missed = [c for c in row['contributors'] if c['missed'] != 0]
    if len(attempts) > len(missed):
        raise ValueError('extra Android formal history attempts')
    decisions = []
    failed = False
    for contributor,attempt in zip(missed,attempts):
        if (failed or not isinstance(attempt,dict) or set(attempt) != {'class_name','method','resolution'}
                or any(attempt[k] != contributor[k] for k in ('class_name','method'))):
            raise ValueError('Android formal history contributor order differs')
        resolution = attempt['resolution']
        if not isinstance(resolution,dict) or resolution.get('policy') != inputs['history_policy']:
            raise ValueError('invalid Android formal history policy')
        if 'reason' in resolution:
            if set(resolution) != {'policy','reason'} or resolution['reason'] != 'no_applicable_compiler_proof':
                raise ValueError('invalid Android formal history rejection')
            failed = True
            continue
        if (set(resolution) != _PROOF_FIELDS
                or resolution['proof'] not in ('unchanged_method','dependency_control_slice')
                or any(resolution[k] != row[k] for k in ('source_root_id','path'))
                or any(resolution[k] != contributor[k] for k in ('class_name','method'))
                or type(resolution['historical_line']) is not int or resolution['historical_line'] < 1
                or not _path(resolution['historical_path'])
                or not isinstance(resolution['mapping_sha256'],str)
                or re.fullmatch('[0-9a-f]{64}',resolution['mapping_sha256']) is None):
            raise ValueError('invalid Android formal history proof')
        owner = dict(build_id=resolution['build_id'],git_sha=resolution['git_sha'],
            input_sha=resolution['input_set_sha256'],completion_sha=resolution['completion_sha256'])
        if owner not in inputs['historical_evidence']:
            raise ValueError('Android formal history owner differs')
        decisions.append(resolution)
    if not failed and len(attempts) != len(missed):
        raise ValueError('incomplete Android formal history attempts')
    result = dict(row,history_resolutions=attempts)
    if not failed:
        result.update(state='covered',historical_evidence=decisions)
    return result


def _logical(rows):
    """Hash old schema-1 canonical UTF-8 JSON plus LF, one row at a time.

    Object keys use publication.encoded's sorting/separators/Unicode rules;
    array and contributor/attempt order is significant. No full plaintext copy
    is produced in memory or on disk by this digest.
    """
    digest = hashlib.sha256()
    size = 0
    def add(data):
        nonlocal size
        digest.update(data)
        size += len(data)
    add(b'{"coverage_engine":"jacoco","lines":[')
    for index,row in enumerate(rows):
        if index:
            add(b',')
        add(encoded(row))
    add(b'],"schema_version":1}\n')
    return dict(size=size,sha256=digest.hexdigest())


def encode(inputs, raw, formal):
    """Accept only the proven transformation, comparing every field and type."""
    if inputs.get('formal_format') != FORMAT or not isinstance(raw,list) or not isinstance(formal,list):
        raise ValueError('unsupported Android formal overlay')
    _coordinates(raw)
    if len(raw) != len(formal):
        raise ValueError('Android formal line inventory differs')
    changes = []
    for index,(before,after) in enumerate(zip(raw,formal)):
        restored = before
        if isinstance(after,dict) and 'history_resolutions' in after:
            attempts = after['history_resolutions']
            restored = _inherited(before,attempts,inputs)
            changes.append(dict(raw_line=index,history_resolutions=attempts))
        # Python equality alone equates booleans/integers/floats. Canonical bytes
        # preserve JSON value types as well as all fields and list ordering.
        if encoded(restored) != encoded(after):
            raise ValueError('unsupported Android formal raw difference')
    return dict(schema_version=1,format=FORMAT,input_set_sha256=identity(inputs),
        line_count=len(raw),changes=changes,logical=_logical(formal))


def _rows(document, inputs, raw):
    """Validate the strict overlay and yield reconstructed rows without mutation."""
    if (not isinstance(document,dict) or set(document) != {'schema_version','format',
            'input_set_sha256','line_count','changes','logical'}
            or type(document['schema_version']) is not int or document['schema_version'] != 1
            or document['format'] != FORMAT or inputs.get('formal_format') != FORMAT
            or document['input_set_sha256'] != identity(inputs)
            or type(document['line_count']) is not int or document['line_count'] != len(raw)
            or not isinstance(document['changes'],list)):
        raise ValueError('invalid Android formal overlay contract')
    _coordinates(raw)
    changes = iter(document['changes'])
    end = object()
    pending = next(changes,end)
    previous = -1
    for index,row in enumerate(raw):
        if pending is not end:
            if (not isinstance(pending,dict) or set(pending) != {'raw_line','history_resolutions'}
                    or type(pending['raw_line']) is not int
                    or not previous < pending['raw_line'] < len(raw)):
                raise ValueError('invalid Android formal raw line index')
            if pending['raw_line'] == index:
                row = _inherited(row,pending['history_resolutions'],inputs)
                previous = index
                pending = next(changes,end)
        yield row
    if pending is not end:
        raise ValueError('extra Android formal overlay change')


def validate(document, inputs, raw):
    """Verify the complete logical proof without materializing expanded rows."""
    logical = document.get('logical') if isinstance(document,dict) else None
    if (not isinstance(logical,dict) or set(logical) != {'size','sha256'}
            or type(logical['size']) is not int or logical['size'] < 0
            or logical != _logical(_rows(document,inputs,raw))):
        raise ValueError('Android formal logical evidence differs')


def decode(document, inputs, raw):
    """Expose the original whole-Build schema-1 document for audit/export callers."""
    validate(document,inputs,raw)
    return dict(schema_version=1,coverage_engine='jacoco',lines=list(_rows(document,inputs,raw)))


def _unique(pairs):
    """Reject duplicate JSON fields instead of silently choosing their last value."""
    result = {}
    for key,value in pairs:
        if key in result:
            raise ValueError('duplicate Android formal overlay field')
        result[key] = value
    return result


def load(store, directory, inputs, raw, *, expand=False):
    """Consume completion-verified files, retaining whole-raw capacity and identity.

    The caller validates the formal completion and resolves current_raw first.
    Rehash that exact raw/completion after decoding to reject dependency drift.
    Ordinary report metadata bounds do not apply to this whole-Build evidence.
    """
    from .android_evidence import file_identity
    with (directory/OUTPUT).open('r',encoding='utf-8') as stream:
        document = json.load(stream,object_pairs_hook=_unique)
    with (raw['directory']/'line-evidence.json').open('r',encoding='utf-8') as stream:
        rows = json.load(stream)['lines']
    result = decode(document,inputs,rows) if expand else validate(document,inputs,rows)
    if (file_identity(raw['directory']/'line-evidence.json') != inputs['current_raw']['export']
            or file_identity(raw['directory']/'complete.json') != inputs['current_raw']['completion']):
        raise ValueError('Android formal raw changed during overlay validation')
    return result
