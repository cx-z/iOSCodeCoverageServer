"""Versioned formal-to-current-independent binding; no paths or mutable pointers."""

from ioscoverage.analysis.android.publication import identity
from .android_independent_contract import (FORMAT as INDEPENDENT_FORMAT,RAW_OUTPUTS,
    validate_outputs as validate_independent_outputs,validate_snapshots,validate_intermediates)


FORMAT = 'android-formal-raw-reference/1'
FIXED_FORMAT = 'android-formal-fixed-reference/1'
from .android_fixed_contract import FIXED_OUTPUTS,is_fixed_output


def validate_outputs(inputs, outputs):
    """Keep formal duties explicit while canonical raw lives only in independent."""
    current_inputs(inputs)
    validate_intermediates(inputs, outputs)
    required = (RAW_OUTPUTS - {'line-evidence.json'}) | {
        'commands.json','formal-line-evidence.json','cumulative-line-coverage.json'}
    if inputs['formal_format'] == FIXED_FORMAT:
        required -= FIXED_OUTPUTS
        if any(is_fixed_output(name) for name in outputs):
            raise ValueError('unexpected Android formal fixed-data mirror')
    if not required <= outputs.keys() or 'line-evidence.json' in outputs:
        raise ValueError('incomplete Android formal reference outputs')


def current_inputs(inputs):
    """Derive raw inputs without the reference itself, avoiding identity recursion.

    Absent formal format keeps the historical full/raw-1 recovery formula.
    New formal identities add only format/reference after computing raw identity.
    """
    result = dict(inputs, independent=True, historical_evidence=[])
    if 'formal_format' in inputs or 'current_raw' in inputs:
        if (inputs.get('formal_format') not in (FORMAT,FIXED_FORMAT) or 'current_raw' not in inputs
                or inputs.get('independent_format') != INDEPENDENT_FORMAT
                or inputs.get('independent') is not False):
            raise ValueError('unsupported Android formal raw reference')
        result.pop('formal_format')
        result.pop('current_raw')
    return result


def resolve(store, inputs, *, full=True):
    """Fully verify the exact raw dependency, including actual Runs/tool/policy.

    The returned completion's export descriptor covers the entire canonical raw
    file. It is never the input hash, completion hash or graph logical hash.
    Writers and offline cleanup verify the complete independent output set.
    Legacy raw-reference reads keep fixed duties local. Fixed-reference reads
    also verify every external fixed role and the logical graph, without running
    selection or validating unrelated independent-only outputs.
    """
    from .android_evidence import file_identity
    expected = current_inputs(inputs)
    ref = inputs['current_raw']
    if (set(ref) != {'build_id', 'input_set_sha256', 'completion', 'export'}
            or ref['build_id'] != expected['build_id']
            or ref['input_set_sha256'] != identity(expected)):
        raise ValueError('Android formal raw ownership differs')
    cycle,build,sha = expected['cycle_id'],ref['build_id'],ref['input_set_sha256']
    if not store._is_uuid(cycle) or not store._is_uuid(build) or not store._is_sha256(sha):
        raise ValueError('invalid Android formal raw identity')
    directory = store.analysis_root/'android-build'/cycle/build/sha
    for path in (store.analysis_root,store.analysis_root/'android-build',directory.parent.parent,directory.parent,directory):
        if path.is_symlink() or not path.is_dir():
            raise ValueError('unsafe Android formal raw ancestry')
    if file_identity(directory/'complete.json') != ref['completion']:
        raise ValueError('Android formal raw completion differs')
    complete = store._load_json(directory/'complete.json')
    if (type(complete.get('schema_version')) is not int or complete['schema_version'] != 1
            or complete.get('status') != 'complete' or complete.get('cycle_input_set_sha256') != sha):
        raise ValueError('incomplete Android formal raw contract')
    outputs = complete['outputs']
    actual = store._load_json(directory/'inputs.json')
    if (actual != expected or file_identity(directory/'inputs.json') != outputs['inputs.json']
            or outputs['line-evidence.json'] != ref['export']):
        raise ValueError('Android formal raw inputs or export differ')
    validate_independent_outputs(actual,outputs)
    from .android_fixed_contract import resolve as resolve_fixed
    fixed = resolve_fixed(store,directory,actual,outputs)
    fixed_directory = fixed['directory']
    fixed_outputs = fixed['outputs']
    if full:
        store._validate_result_directory(directory,'complete.json','cycle_input_set_sha256',sha)
        validate_snapshots(store._load_json(fixed_directory/'source-index.json'),fixed_outputs)
    elif file_identity(directory/'line-evidence.json') != ref['export']:
        raise ValueError('Android formal raw export changed')
    if inputs['formal_format'] == FIXED_FORMAT:
        # The physical completion already binds each role's SHA/size. Do not
        # duplicate thousands of descriptors inside formal inputs or follow paths
        # supplied by a caller. Only fixed sibling roles and digest snapshots exist.
        index = store._load_json(fixed_directory/'source-index.json')
        validate_snapshots(index,fixed_outputs)
        snapshots = {'source-snapshots/'+s['sha256'] for s in index['files']}
        roles = set(fixed_outputs)
        if roles - FIXED_OUTPUTS != snapshots:
            raise ValueError('Android fixed snapshot inventory differs')
        for name in roles:
            safe = store._safe_relative_name(name)
            if (fixed_directory/safe).parent.is_symlink():
                raise ValueError('unsafe Android fixed role ancestry')
            if not full and 'fixed_storage' not in actual and file_identity(fixed_directory/safe) != fixed_outputs[name]:
                raise ValueError('Android fixed output changed')
            if name in snapshots and fixed_outputs[name]['sha256'] != name.split('/')[1]:
                raise ValueError('Android fixed source identity differs')
        from ioscoverage.analysis.android.structure_storage import FORMAT as GRAPH_FORMAT,rows
        if 'structure_storage' in actual and (actual['structure_storage'] != GRAPH_FORMAT
                or 'engine/method-structure.tsv' in fixed_outputs):
            raise ValueError('Android fixed graph representation differs')
        # Exhaust the bounded codec, including gzip EOF/CRC and logical SHA/size.
        if 'fixed_storage' not in actual:
            for _ in rows(fixed_directory/'engine/method-structure.tsv'):
                pass
    if file_identity(directory/'complete.json') != ref['completion']:
        raise ValueError('Android formal raw completion changed during validation')
    return dict(directory=directory,inputs=actual,completion=complete,reference=ref,
                fixed_directory=fixed_directory,fixed_outputs=fixed_outputs)
