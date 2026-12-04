"""Exact same-Cycle/Build fixed dependency, with no Run-set or path indirection."""

from ioscoverage.analysis.android.publication import identity,file_identity

FORMAT = 'android-independent-fixed-reference/1'
REFERENCE = 'fixed-reference.json'
GRAPH_OUTPUTS = frozenset(('engine/method-structure.tsv.gz','engine/method-structure.tsv.storage.json'))
FIXED_OUTPUTS = frozenset(('source-index.json','class-index.json','build-chain.json',
    'engine/class-metadata.tsv','engine/method-structure.tsv',
    'engine/method-structure.tsv.gz','engine/method-structure.tsv.storage.json'))


def is_fixed_output(name):
    """Recognize only fixed roles; snapshot names are validated against the index."""
    return name in FIXED_OUTPUTS or name.startswith('source-snapshots/')


def fixed_inputs(inputs):
    """Bind every producer field except actual Runs and independent/formal duties.

    Manifest SHA binds the validated bundle/class/source inventory and exclusions.
    Engine binds helper/ASM/JDK and server policies. Selection is a deterministic
    function of that inventory; physical staged-role equality is checked on reuse.
    The completion reference is an output, so no identity is recursively derived.
    """
    if inputs.get('fixed_storage') != FORMAT:
        raise ValueError('unsupported Android fixed storage')
    if 'formal_format' in inputs or 'current_raw' in inputs:
        raise ValueError('fixed identity requires independent inputs')
    return {k:v for k,v in inputs.items() if k not in ('runs','independent','historical_evidence')}


def object_directory(store, inputs):
    """Derive a confined namespace solely from validated Cycle/Build/input identity."""
    fixed = fixed_inputs(inputs)
    cycle,build = fixed['cycle_id'],fixed['build_id']
    if not store._is_uuid(cycle) or not store._is_uuid(build):
        raise ValueError('invalid Android fixed owner')
    directory = store.analysis_root/'android-fixed'/cycle/build/identity(fixed)
    for path in (store.analysis_root,*reversed(tuple(directory.parents)[:3]),directory):
        if path.is_symlink() or (path.exists() and not path.is_dir()):
            raise ValueError('unsafe Android fixed ancestry')
    return directory


def validate_roles(store, directory, outputs):
    """Require the exact gzip role set and digest-addressed source inventory."""
    index = store._load_json(directory/'source-index.json')
    snapshots = set()
    for source in index['files']:
        sha = source['sha256']
        if not store._is_sha256(sha):
            raise ValueError('invalid Android fixed source digest')
        snapshots.add('source-snapshots/'+sha)
    expected = (FIXED_OUTPUTS-{'engine/method-structure.tsv'}) | snapshots | {'inputs.json'}
    if set(outputs) != expected:
        raise ValueError('Android fixed role inventory differs')
    if any(outputs[name]['sha256'] != name.split('/')[1] for name in snapshots):
        raise ValueError('Android fixed snapshot bytes differ')


def resolve(store, directory, inputs, outputs):
    """Verify completion-bound fixed dependency; legacy stays wholly local.

    Called only by full consumers, never MR cache identity discovery. There is no
    global proof cache; each caller owns its immutable validation result.
    """
    if 'fixed_storage' not in inputs:
        return dict(directory=directory,outputs={k:v for k,v in outputs.items() if is_fixed_output(k)})
    destination = object_directory(store,inputs)
    if REFERENCE not in outputs or any(is_fixed_output(n) for n in outputs):
        raise ValueError('invalid Android fixed reference duties')
    if file_identity(directory/REFERENCE) != outputs[REFERENCE]:
        raise ValueError('Android fixed reference changed')
    ref = store._load_json(directory/REFERENCE)
    key = identity(fixed_inputs(inputs))
    if (set(ref) != {'format','fixed_input_sha256','completion'} or ref['format'] != FORMAT
            or ref['fixed_input_sha256'] != key):
        raise ValueError('Android fixed reference identity differs')
    return resolve_object(store,inputs,ref)


def resolve_object(store, inputs, ref):
    """Fully validate an exact completed object, before generation or dependency use.

    The caller binds the physical completion before this scan. No validation
    exception is an absent object; only the producer may decide exact absence.
    """
    destination = object_directory(store,inputs)
    key = identity(fixed_inputs(inputs))
    if ref != dict(format=FORMAT,fixed_input_sha256=key,completion=ref['completion']):
        raise ValueError('Android fixed object reference differs')
    marker = destination/'complete.json'
    if file_identity(marker) != ref['completion']:
        raise ValueError('Android fixed completion differs')
    if any(p.is_symlink() for p in destination.rglob('*')):
        raise ValueError('unsafe Android fixed output')
    complete = store._validate_result_directory(destination,'complete.json','fixed_input_sha256',key)
    if type(complete.get('schema_version')) is not int or complete['schema_version'] != 1:
        raise ValueError('unsupported Android fixed completion')
    if store._load_json(destination/'inputs.json') != fixed_inputs(inputs):
        raise ValueError('Android fixed inputs differ')
    validate_roles(store,destination,complete['outputs'])
    from ioscoverage.analysis.android.structure_storage import FORMAT as GRAPH_FORMAT,rows
    if inputs.get('structure_storage') != GRAPH_FORMAT:
        raise ValueError('Android fixed graph policy differs')
    for _ in rows(destination/'engine/method-structure.tsv'):
        pass
    if file_identity(marker) != ref['completion']:
        raise ValueError('Android fixed completion changed during validation')
    return dict(directory=destination,outputs={k:v for k,v in complete['outputs'].items()
        if is_fixed_output(k)},reference=ref)
