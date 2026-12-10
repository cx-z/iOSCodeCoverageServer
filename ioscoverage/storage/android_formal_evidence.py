"""Lossless formal history overlay over an exactly bound, ordered current raw.

This codec knows only history.inherit's existing transformation: counters and
contributors never change; each missed contributor is attempted in order until
the first failure. A complete successful attempt list supplies the inherited
state and historical_evidence. It is not a general JSON patch format.
"""

import hashlib
import json
import os
import re

from ioscoverage.analysis.android.publication import encoded,identity


LEGACY_FORMAT = 'android-formal-evidence-delta/1'
POSITIONAL_FORMAT = 'android-formal-evidence-delta/2'
FORMAT = 'android-formal-evidence-delta/3'
FORMATS = (LEGACY_FORMAT,POSITIONAL_FORMAT,FORMAT)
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


def _restore_attempts(row, attempts, inputs):
    """Bind positional attempts to the missed-contributor prefix by position, never name.

    Repeated identities remain distinct positions. Empty/extra/incomplete prefixes
    and attempts after rejection are rejected by the unchanged inheritance gate.
    No explicit contributor index or identity lookup is needed.
    """
    missed = [c for c in row['contributors'] if c['missed'] != 0]
    if not isinstance(attempts,list) or len(attempts) > len(missed):
        raise ValueError('invalid Android formal compact attempts')
    restored = []
    for contributor,attempt in zip(missed,attempts):
        if not isinstance(attempt,dict):
            raise ValueError('invalid Android formal compact attempt fields')
        if inputs['formal_format'] == FORMAT and set(attempt) == {'rejected'}:
            if attempt['rejected'] is not True:
                raise ValueError('invalid Android formal rejection marker')
            resolution = dict(policy=inputs['history_policy'],reason='no_applicable_compiler_proof')
        elif set(attempt) == {'resolution'}:
            resolution = attempt['resolution']
            if inputs['formal_format'] == FORMAT and isinstance(resolution,dict) and 'reason' in resolution:
                raise ValueError('expanded Android formal rejection in compact format')
        else:
            raise ValueError('invalid Android formal compact attempt fields')
        restored.append(dict(class_name=contributor['class_name'],method=contributor['method'],
                             resolution=resolution))
    return restored


def _compact_attempt(attempt, version):
    """Encode only the validated fixed rejection; successful proofs stay complete."""
    if version == FORMAT and 'reason' in attempt['resolution']:
        return dict(rejected=True)
    return dict(resolution=attempt['resolution'])


def _check_policy(inputs):
    """The new rejection role authorizes only the supported compiler policy."""
    if inputs.get('formal_format') == FORMAT and inputs.get('history_policy') != 'android-method-graph/3':
        raise ValueError('unsupported Android formal rejection policy')


def _logical(rows, *, observe=None):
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
        if observe is not None:
            observe(row)
        if index:
            add(b',')
        add(encoded(row))
    add(b'],"schema_version":1}\n')
    return dict(size=size,sha256=digest.hexdigest())


def _check_lines(inputs, raw, formal):
    """Check the complete line inventory before encoding any staged bytes."""
    if inputs.get('formal_format') not in FORMATS or not isinstance(raw,list) or not isinstance(formal,list):
        raise ValueError('unsupported Android formal overlay')
    _check_policy(inputs)
    _coordinates(raw)
    if len(raw) != len(formal):
        raise ValueError('Android formal line inventory differs')


def _changes(inputs, raw, formal):
    """Validate each complete row before yielding its original ordered attempts.

    Inputs belong to this invocation. Nothing is mutated or retained across rows;
    even the compact attempt wrappers are unnecessary on the production writer.
    """
    for index,(before,after) in enumerate(zip(raw,formal)):
        restored = before
        if isinstance(after,dict) and 'history_resolutions' in after:
            attempts = after['history_resolutions']
            restored = _inherited(before,attempts,inputs)
        # Python equality alone equates booleans/integers/floats. Canonical bytes
        # preserve JSON value types as well as all fields and list ordering.
        if encoded(restored) != encoded(after):
            raise ValueError('unsupported Android formal raw difference')
        if 'history_resolutions' in restored:
            yield index,attempts


def encode(inputs, raw, formal):
    """Materialize a document for audit callers; production uses streamed write."""
    _check_lines(inputs,raw,formal)
    changes = []
    for index,attempts in _changes(inputs,raw,formal):
        stored = ([_compact_attempt(a,inputs['formal_format']) for a in attempts]
                  if inputs['formal_format'] != LEGACY_FORMAT else attempts)
        changes.append(dict(raw_line=index,history_resolutions=stored))
    return dict(schema_version=1,format=inputs['formal_format'],input_set_sha256=identity(inputs),
        line_count=len(raw),changes=changes,logical=_logical(formal))


def write(path, inputs, raw, formal):
    """Write identical canonical bytes exclusively in private staging, then fsync.

    The caller publishes only after this returns and dependencies are reverified.
    Failure may leave partial private evidence, never a completion or publication.
    Apart from the existing coordinate-uniqueness set, comparison holds one row
    and serialization one resolution, not a complete changes list, compact
    attempt array or full plaintext buffer.
    """
    _check_lines(inputs,raw,formal)
    with path.open('xb') as output:
        output.write(b'{"changes":[')
        first = True
        for index,attempts in _changes(inputs,raw,formal):
            if not first:
                output.write(b',')
            first = False
            output.write(b'{"history_resolutions":[')
            for position,attempt in enumerate(attempts):
                if position:
                    output.write(b',')
                if inputs['formal_format'] == FORMAT and 'reason' in attempt['resolution']:
                    output.write(b'{"rejected":true}')
                elif inputs['formal_format'] != LEGACY_FORMAT:
                    output.write(b'{"resolution":')
                    output.write(encoded(attempt['resolution']))
                    output.write(b'}')
                else:
                    output.write(encoded(attempt))
            output.write(b'],"raw_line":'+encoded(index)+b'}')
        metadata = dict(format=inputs['formal_format'],input_set_sha256=identity(inputs),
            line_count=len(raw),logical=_logical(formal),schema_version=1)
        # Sorted canonical keys put changes first. The remaining object suffix
        # uses the same encoder as audit encode and includes the sole final LF.
        output.write(b'],'+encoded(metadata)[1:]+b'\n')
        output.flush()
        os.fsync(output.fileno())


def _rows(document, inputs, raw):
    """Validate the strict overlay and yield reconstructed rows without mutation."""
    if (not isinstance(document,dict) or set(document) != {'schema_version','format',
            'input_set_sha256','line_count','changes','logical'}
            or type(document['schema_version']) is not int or document['schema_version'] != 1
            or document['format'] != inputs.get('formal_format') or inputs.get('formal_format') not in FORMATS
            or document['input_set_sha256'] != identity(inputs)
            or type(document['line_count']) is not int or document['line_count'] != len(raw)
            or not isinstance(document['changes'],list)):
        raise ValueError('invalid Android formal overlay contract')
    _check_policy(inputs)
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
                attempts = pending['history_resolutions']
                if inputs['formal_format'] != LEGACY_FORMAT:
                    attempts = _restore_attempts(row,attempts,inputs)
                row = _inherited(row,attempts,inputs)
                previous = index
                pending = next(changes,end)
        yield row
    if pending is not end:
        raise ValueError('extra Android formal overlay change')


def validate(document, inputs, raw, *, observe=None):
    """Verify the complete logical proof without materializing expanded rows."""
    logical = document.get('logical') if isinstance(document,dict) else None
    if (not isinstance(logical,dict) or set(logical) != {'size','sha256'}
            or type(logical['size']) is not int or logical['size'] < 0
            or logical != _logical(_rows(document,inputs,raw),observe=observe)):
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


def load(store, directory, inputs, raw, *, expand=False, observe=None):
    """Consume completion-verified files, retaining whole-raw capacity and identity.

    The caller validates the formal completion and resolves current_raw first.
    Rehash that exact raw/completion after decoding to reject dependency drift.
    Ordinary report metadata bounds do not apply to this whole-Build evidence.
    """
    from .android_evidence import file_identity
    with (directory/OUTPUT).open('r',encoding='utf-8') as stream:
        document = json.load(stream,object_pairs_hook=_unique)
    from .android_raw import load as load_raw
    rows = load_raw(raw['directory']/'line-evidence.json',raw['inputs'],expected=inputs['current_raw']['export'])['lines']
    result = decode(document,inputs,rows) if expand else validate(document,inputs,rows,observe=observe)
    if (file_identity(raw['directory']/'line-evidence.json') != inputs['current_raw']['export']
            or file_identity(raw['directory']/'complete.json') != inputs['current_raw']['completion']):
        raise ValueError('Android formal raw changed during overlay validation')
    return result
