"""Result-local class, source and contributor identities; complete raw facts remain ordered and lossless."""

import hashlib
import json
import os
import re

from ioscoverage.analysis.android.publication import encoded


FORMAT = 'android-raw-contributors/1'
SOURCE_FORMAT = 'android-raw-sources/1'
CLASS_FORMAT = 'android-raw-classes/1'
OCCURRENCE_FORMAT = 'android-raw-occurrences/1'
FORMATS = (FORMAT,SOURCE_FORMAT,CLASS_FORMAT,OCCURRENCE_FORMAT)
CLASS_FIELDS = ('class_name','class_id','class_sha256','smap_sha256')
IDENTITY_FIELDS = ('class_name','class_id','class_sha256','method','smap_sha256')
FACT_FIELDS = ('original_line','covered','missed')
# New representations have explicit independent physical and expanded budgets.
# Legacy raw retains its original whole-Build capacity and input contract.
MAX_PHYSICAL_BYTES = 2 * 1024**3
MAX_LOGICAL_BYTES = 4 * 1024**3


def policy(inputs):
    """Absent policy means expanded legacy; never infer a new contract from bytes."""
    if 'raw_storage' in inputs and (inputs['raw_storage'] not in FORMATS
            or inputs.get('independent_format') != 'android-independent-raw/1'):
        raise ValueError('unsupported Android raw storage')
    return inputs.get('raw_storage')


def _unique(pairs):
    """Reject ambiguous JSON fields throughout a new-format document."""
    result = {}
    for key,value in pairs:
        if key in result:
            raise ValueError('duplicate Android raw field')
        result[key] = value
    return result


def _encoded(value):
    """Use canonical JSON types, rejecting non-finite and non-JSON values."""
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8')


def _identity(value):
    """Require all five current identity fields; extensions need an explicit version."""
    if (not isinstance(value,dict) or set(value) != set(IDENTITY_FIELDS)
            or any(not isinstance(value[k],str) or not value[k] for k in IDENTITY_FIELDS)
            or any(re.fullmatch('[0-9a-f]{64}',value[k]) is None for k in ('class_sha256','smap_sha256'))):
        raise ValueError('invalid Android contributor identity')
    return tuple(value[k] for k in IDENTITY_FIELDS)


def _facts(value):
    """Keep per-occurrence coordinates and instruction counts with exact JSON types."""
    if (any(type(value.get(k)) is not int or value[k] < 0 for k in FACT_FIELDS)
            or value['original_line'] == 0 or value['covered']+value['missed'] == 0):
        raise ValueError('invalid Android contributor facts')


def _coordinates(rows):
    """Validate every raw coordinate, including roots and rows outside an MR query."""
    seen = set()
    for row in rows:
        if (not isinstance(row,dict) or not isinstance(row.get('source_root_id'),str) or not row['source_root_id']
                or not isinstance(row.get('path'),str) or row['path'].startswith('/') or '\\' in row['path']
                or any(p in ('','.','..') for p in row['path'].split('/'))
                or type(row.get('line')) is not int or row['line'] < 1
                or not isinstance(row.get('contributors'),list)
                or any(type(row.get(k)) is not int or row[k] < 0 for k in ('covered','missed'))
                or row.get('state') not in ('covered','uncovered','unknown','not_measurable')
                or {'history_resolutions','historical_evidence'} & row.keys()):
            raise ValueError('invalid Android raw coordinate')
        key = row['source_root_id'],row['path'],row['line']
        if key in seen:
            raise ValueError('duplicate Android raw coordinate')
        seen.add(key)


def _chunks(metadata, rows):
    """Serialize the entire expanded schema-1 object one row at a time."""
    yield b'{'
    for position,key in enumerate(sorted((*metadata,'lines'))):
        if position:
            yield b','
        yield _encoded(key)+b':'
        if key == 'lines':
            yield b'['
            for index,row in enumerate(rows):
                if index:
                    yield b','
                yield _encoded(row)
            yield b']'
        else:
            yield _encoded(metadata[key])
    yield b'}\n'


def _logical(metadata, rows):
    """An additional complete logical proof, never an export or input identity."""
    digest,size = hashlib.sha256(),0
    for chunk in _chunks(metadata,rows):
        size += len(chunk)
        if size > MAX_LOGICAL_BYTES:
            raise ValueError('Android raw logical capacity exceeded')
        digest.update(chunk)
    return dict(size=size,sha256=digest.hexdigest())


def _metadata(document):
    """Preserve every non-line field while requiring the actual raw schema and role."""
    if (not isinstance(document,dict) or type(document.get('schema_version')) is not int
            or document['schema_version'] != 1 or document.get('coverage_engine') != 'jacoco'
            or not isinstance(document.get('lines'),list) or 'format' in document):
        raise ValueError('invalid Android expanded raw contract')
    return {k:v for k,v in document.items() if k != 'lines'}


def _table(rows):
    """Deterministic first-occurrence identities; no shared state or cross-result pool."""
    table,indices = [],{}
    for row in rows:
        for contributor in row['contributors']:
            if not isinstance(contributor,dict) or set(contributor) != set(IDENTITY_FIELDS+FACT_FIELDS):
                raise ValueError('unsupported Android contributor fields')
            value = {k:contributor[k] for k in IDENTITY_FIELDS}
            key = _identity(value)
            _facts(contributor)
            if key not in indices:
                indices[key] = len(table)
                table.append(value)
    return table,indices


def _source(value):
    """Exactly one root/path identity; module/source ownership remains in fixed proof."""
    if (not isinstance(value,dict) or set(value) != {'source_root_id','path'}
            or not isinstance(value['source_root_id'],str) or not value['source_root_id']
            or not isinstance(value['path'],str) or value['path'].startswith('/') or '\\' in value['path']
            or any(p in ('','.','..') for p in value['path'].split('/'))):
        raise ValueError('invalid Android raw source identity')
    return value['source_root_id'],value['path']


def _sources(rows):
    """Share only exact row identities, in deterministic first-occurrence order."""
    table,indices = [],{}
    for row in rows:
        if 'source_index' in row:
            raise ValueError('Android raw source reference conflicts with original field')
        value = {k:row[k] for k in ('source_root_id','path')}
        key = _source(value)
        if key not in indices:
            indices[key] = len(table)
            table.append(value)
    return table,indices


def _restore_sources(rows, table):
    """Prove every source role and ordered index before full coordinate validation."""
    if not isinstance(table,list):
        raise ValueError('invalid Android raw source table')
    keys = [_source(value) for value in table]
    if len(set(keys)) != len(keys):
        raise ValueError('duplicate Android raw source identity')
    used = set()
    for row in rows:
        if (not isinstance(row,dict) or 'source_index' not in row
                or {'source_root_id','path'} & row.keys()):
            raise ValueError('invalid Android raw source reference role')
        index = row['source_index']
        if type(index) is not int or not 0 <= index < len(table):
            raise ValueError('invalid Android raw source index')
        if index not in used:
            if index != len(used):
                raise ValueError('Android source first-occurrence order differs')
            used.add(index)
        del row['source_index']
        row.update(table[index])
    if len(used) != len(table):
        raise ValueError('unused Android raw source identity')


def _class(value):
    """Share only the complete typed class binding; method remains in each identity."""
    if (not isinstance(value,dict) or set(value) != set(CLASS_FIELDS)
            or any(not isinstance(value[k],str) or not value[k] for k in CLASS_FIELDS)
            or any(re.fullmatch('[0-9a-f]{64}',value[k]) is None for k in ('class_sha256','smap_sha256'))):
        raise ValueError('invalid Android raw class identity')
    return tuple(value[k] for k in CLASS_FIELDS)


def _classes(identities):
    """Factor validated contributor identities in their original first-use order."""
    table,indices,compact = [],{},[]
    for identity in identities:
        key = tuple(identity[k] for k in CLASS_FIELDS)
        if key not in indices:
            indices[key] = len(table)
            table.append({k:identity[k] for k in CLASS_FIELDS})
        compact.append(dict(class_index=indices[key],method=identity['method']))
    return table,compact


def _restore_classes(identities, table):
    """Validate every class and reference, then restore the ordered identity table."""
    if not isinstance(table,list):
        raise ValueError('invalid Android raw class table')
    keys = [_class(value) for value in table]
    if len(set(keys)) != len(keys):
        raise ValueError('duplicate Android raw class identity')
    used,restored = set(),[]
    for value in identities:
        if not isinstance(value,dict) or set(value) != {'class_index','method'}:
            raise ValueError('invalid Android raw class reference role')
        index = value['class_index']
        if type(index) is not int or not 0 <= index < len(table):
            raise ValueError('invalid Android raw class index')
        if index not in used:
            if index != len(used):
                raise ValueError('Android class first-occurrence order differs')
            used.add(index)
        restored.append(dict(table[index],method=value['method']))
    if len(used) != len(table):
        raise ValueError('unused Android raw class identity')
    return restored


def write(path, inputs, document):
    """Write only private staging; proof/table precede fsynced immutable publication."""
    version = policy(inputs)
    if version not in FORMATS:
        raise ValueError('Android raw writer requires explicit policy')
    metadata = _metadata(document)
    rows = document['lines']
    _coordinates(rows)
    table,indices = _table(rows)
    sources,source_indices = _sources(rows) if version in (SOURCE_FORMAT,CLASS_FORMAT,OCCURRENCE_FORMAT) else (None,None)
    classes,stored_table = _classes(table) if version in (CLASS_FORMAT,OCCURRENCE_FORMAT) else (None,table)
    logical = _logical(metadata,rows)
    with path.open('xb') as output:
        # Canonical sorted wrapper keys; compact rows never duplicate the full list.
        output.write(b'{')
        if version in (CLASS_FORMAT,OCCURRENCE_FORMAT):
            output.write(b'"classes":'+_encoded(classes)+b',')
        output.write(b'"format":'+encoded(version)+b',"identities":'+_encoded(stored_table)+b',"lines":[')
        for index,row in enumerate(rows):
            if index:
                output.write(b',')
            if version == OCCURRENCE_FORMAT:
                contributors = [[indices[tuple(c[k] for k in IDENTITY_FIELDS)],
                    c['original_line'],c['covered'],c['missed']] for c in row['contributors']]
            else:
                contributors = [dict(identity=indices[tuple(c[k] for k in IDENTITY_FIELDS)],
                    **{k:c[k] for k in FACT_FIELDS}) for c in row['contributors']]
            compact_row = dict(row,contributors=contributors)
            if version in (SOURCE_FORMAT,CLASS_FORMAT,OCCURRENCE_FORMAT):
                compact_row['source_index'] = source_indices[row['source_root_id'],row['path']]
                del compact_row['source_root_id'],compact_row['path']
            output.write(_encoded(compact_row))
            if output.tell() > MAX_PHYSICAL_BYTES:
                raise ValueError('Android raw physical capacity exceeded')
        output.write(b'],"logical":'+encoded(logical)+b',"raw":'+_encoded(metadata)+b',"schema_version":1')
        if version in (SOURCE_FORMAT,CLASS_FORMAT,OCCURRENCE_FORMAT):
            output.write(b',"sources":'+_encoded(sources))
        output.write(b'}\n')
        if output.tell() > MAX_PHYSICAL_BYTES:
            raise ValueError('Android raw physical capacity exceeded')
        output.flush()
        os.fsync(output.fileno())


def decode(document, inputs):
    """Restore full independent dictionaries in place, preserving every array position."""
    version = policy(inputs)
    if version not in FORMATS:
        if isinstance(document,dict) and 'format' in document:
            raise ValueError('Android raw bytes lack their input policy')
        if not isinstance(document,dict) or not isinstance(document.get('lines'),list):
            raise ValueError('invalid Android legacy raw coordinates')
        # Reader-required coordinates remain mandatory even after every compact
        # marker/reference is removed. Other legacy fields/extensions stay verbatim.
        for row in document['lines']:
            if (not isinstance(row,dict) or not isinstance(row.get('source_root_id'),str)
                    or not isinstance(row.get('path'),str) or type(row.get('line')) is not int):
                raise ValueError('invalid Android legacy raw coordinate')
        return document
    fields = {'format','identities','lines','logical','raw','schema_version'}
    if version in (SOURCE_FORMAT,CLASS_FORMAT,OCCURRENCE_FORMAT):
        fields.add('sources')
    if version in (CLASS_FORMAT,OCCURRENCE_FORMAT):
        fields.add('classes')
    if (not isinstance(document,dict) or set(document) != fields
            or document['format'] != version or type(document['schema_version']) is not int or document['schema_version'] != 1
            or not isinstance(document['identities'],list) or not isinstance(document['lines'],list)
            or not isinstance(document['raw'],dict) or 'lines' in document['raw']):
        raise ValueError('invalid Android raw table contract')
    rows,table = document['lines'],document['identities']
    metadata = _metadata(dict(document['raw'],lines=rows))
    if version in (CLASS_FORMAT,OCCURRENCE_FORMAT):
        table = _restore_classes(table,document['classes'])
    keys = [_identity(value) for value in table]
    if len(set(keys)) != len(keys):
        raise ValueError('duplicate Android contributor identity')
    if version in (SOURCE_FORMAT,CLASS_FORMAT,OCCURRENCE_FORMAT):
        _restore_sources(rows,document['sources'])
    _coordinates(rows)
    used = set()
    for row in rows:
        restored = []
        for contributor in row['contributors']:
            if version == OCCURRENCE_FORMAT:
                if not isinstance(contributor,list) or len(contributor) != 4:
                    raise ValueError('invalid Android raw occurrence role')
                # Restore the existing occurrence role before every original typed
                # fact, identity-use, ordering and whole-document proof check.
                contributor = dict(zip(('identity',*FACT_FIELDS),contributor))
            if not isinstance(contributor,dict) or set(contributor) != {'identity',*FACT_FIELDS}:
                raise ValueError('invalid Android raw contributor role')
            index = contributor['identity']
            if type(index) is not int or not 0 <= index < len(table):
                raise ValueError('invalid Android contributor index')
            if index not in used:
                if index != len(used):
                    raise ValueError('Android contributor first-occurrence order differs')
                used.add(index)
            _facts(contributor)
            restored.append(dict(table[index],**{k:contributor[k] for k in FACT_FIELDS}))
        row['contributors'] = restored
    if len(used) != len(table):
        raise ValueError('unused Android contributor identity')
    proof = document['logical']
    if (not isinstance(proof,dict) or set(proof) != {'size','sha256'} or type(proof['size']) is not int
            or proof['size'] < 0 or proof != _logical(metadata,rows)):
        raise ValueError('Android raw logical evidence differs')
    return dict(metadata,lines=rows)


def load(path, inputs, *, expected=None):
    """Bind the actual parsed bytes to the complete physical export, then prove all facts.

    Callers retain their full inventory and terminal drift checks. No successful
    proof, decoded content or mutable state survives this invocation.
    """
    if expected is not None and (not isinstance(expected,dict) or set(expected) != {'size','sha256'}
            or type(expected['size']) is not int or expected['size'] < 0
            or not isinstance(expected['sha256'],str) or re.fullmatch('[0-9a-f]{64}',expected['sha256']) is None):
        raise ValueError('invalid Android raw export descriptor')
    compact = policy(inputs) in FORMATS
    if path.is_symlink() or not path.is_file():
        raise ValueError('unsafe Android raw export')
    with path.open('rb') as source:
        data = source.read(MAX_PHYSICAL_BYTES+1) if compact else source.read()
    if compact and len(data) > MAX_PHYSICAL_BYTES:
        raise ValueError('Android raw physical capacity exceeded')
    if expected is not None and dict(size=len(data),sha256=hashlib.sha256(data).hexdigest()) != expected:
        raise ValueError('Android actual raw export differs')
    document = json.loads(data.decode('utf-8'),object_pairs_hook=_unique) if compact else json.loads(data)
    del data
    result = decode(document,inputs)
    if compact and expected is not None:
        from ioscoverage.analysis.android.publication import file_identity
        if file_identity(path) != expected:
            raise ValueError('Android raw changed during logical validation')
    return result
