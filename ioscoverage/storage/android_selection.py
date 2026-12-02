"""Conservative, provenance-preserving Android independent consumption selection."""

import json

from ioscoverage.analysis.android.publication import identity
from ioscoverage.storage.android_evidence import file_identity
from ioscoverage.storage.reports import CoverageReportError, CoverageReportStore


POLICY = 'android-independent-selection/1'
# These are invocation/identity records or reproducible helper intermediates.
# Every other output, including full Build facts, classifications and graphs,
# must have exactly the same physical bytes. Unknown new outputs are compared too.
VARIABLE_OUTPUTS = frozenset(('inputs.json', 'summary.json', 'commands.json',
    'cumulative-line-coverage.json', 'engine/jacoco.xml', 'engine/merged.exec',
    'engine/method-lines.tsv'))
REQUIRED_OUTPUTS = frozenset(('inputs.json', 'summary.json', 'line-evidence.json',
    'formal-line-evidence.json', 'source-classification.json', 'source-index.json',
    'class-index.json', 'build-chain.json', 'engine/class-metadata.tsv'))


def metadata(root, cycle_id, reference, *, require_contract=True):
    """Read completion-bound small metadata; never use it alone to authorize omission."""
    store = CoverageReportStore(root, None)
    build, sha = reference['build_id'], reference['input_set_sha256']
    if not store._is_uuid(cycle_id) or not store._is_uuid(build) or not store._is_sha256(sha):
        raise ValueError('invalid independent identity')
    directory = root / 'android-build' / cycle_id / build / sha
    for path in (root, root/'android-build', directory.parent.parent, directory.parent, directory):
        if path.is_symlink() or not path.is_dir():
            raise ValueError('unsafe independent ancestry')
    if file_identity(directory/'complete.json') != reference['completion']:
        raise ValueError('independent completion changed')
    complete = store._load_json(directory/'complete.json')
    outputs = complete['outputs']
    if (type(complete.get('schema_version')) is not int or complete['schema_version'] != 1
            or complete.get('status') != 'complete' or not isinstance(outputs,dict)
            or complete.get('cycle_input_set_sha256') != sha
            or (require_contract and not REQUIRED_OUTPUTS <= outputs.keys())):
        raise ValueError('incomplete independent contract')
    if file_identity(directory/'inputs.json') != outputs['inputs.json']:
        raise ValueError('independent inputs changed')
    inputs = store._load_json(directory/'inputs.json')
    if (identity(inputs) != sha or inputs.get('cycle_id') != cycle_id
            or inputs.get('build_id') != build or inputs.get('independent') is not True
            or inputs.get('historical_evidence') != [] or not isinstance(inputs.get('engine'),dict)
            or inputs['engine'].get('jacoco_version') != '0.8.16'
            or not inputs.get('history_policy')):
        raise ValueError('independent ownership changed')
    runs = inputs['runs']
    if not runs or len({r['id'] for r in runs}) != len(runs):
        raise ValueError('invalid independent Run set')
    for run in runs:
        if (set(run) != {'id','build_id','cycle_id','metadata_sha256','payload_size','payload_sha256'}
                or run['build_id'] != build or run['cycle_id'] != cycle_id):
            raise ValueError('invalid independent Run owner')
    graph_outputs = set(outputs) & {'engine/method-structure.tsv',
        'engine/method-structure.tsv.gz','engine/method-structure.tsv.storage.json'}
    if graph_outputs not in ({'engine/method-structure.tsv'},
            {'engine/method-structure.tsv.gz','engine/method-structure.tsv.storage.json'}):
        raise ValueError('missing independent graph')
    return dict(directory=directory, inputs=inputs, completion=complete, reference=reference)


def replacement_reason(old, new):
    """Require exact facts and an earlier consumer before considering a Run superset."""
    a, b = old['inputs'], new['inputs']
    if {k:v for k,v in a.items() if k != 'runs'} != {k:v for k,v in b.items() if k != 'runs'}:
        return 'identity_or_policy_differs'
    newer = {r['id']:r for r in b['runs']}
    if not all(newer.get(r['id']) == r for r in a['runs']):
        return 'run_set_not_contained'
    ao, bo = old['completion']['outputs'], new['completion']['outputs']
    if {k:v for k,v in ao.items() if k not in VARIABLE_OUTPUTS} != {
            k:v for k,v in bo.items() if k not in VARIABLE_OUTPUTS}:
        return 'full_build_facts_differ'
    # The projector chooses the FIRST complete hit. Keeping that same reference
    # preserves input/export SHA for arbitrary future heads, not just today's MR.
    if new['reference']['input_set_sha256'] >= old['reference']['input_set_sha256']:
        return 'consumer_provenance_would_change'
    return None


def validate(item, root):
    """Verify the whole immutable tree before a declared duplicate can be omitted."""
    directory = item['directory']
    if any(p.is_symlink() for p in directory.rglob('*')):
        raise ValueError('unsafe independent output')
    CoverageReportStore(root,None)._validate_result_directory(directory,'complete.json',
        'cycle_input_set_sha256',item['reference']['input_set_sha256'])
    if file_identity(directory/'complete.json') != item['reference']['completion']:
        raise ValueError('independent completion changed during validation')


def derived_semantics(item):
    """Compare frozen diff/summary too, ignoring only their own input ID and clock."""
    sha = item['reference']['input_set_sha256']
    def normalize(value):
        if isinstance(value,list):
            return [normalize(v) for v in value]
        if isinstance(value,dict):
            return {k:('self' if k in ('input_set_sha256','cycle_input_set_sha256') and v == sha
                       else normalize(v)) for k,v in value.items()}
        return value
    summary = json.loads((item['directory']/'summary.json').read_bytes())
    summary.pop('completed_at',None)
    return normalize(dict(summary=summary,lines=json.loads(
        (item['directory']/'cumulative-line-coverage.json').read_bytes())))


def selection(root, cycle_id, references):
    """Return ordered consumers and proof pairs; invalid evidence stays discoverable.

    No persisted selection, mutable cache or new publication lifetime is added.
    Only potentially redundant pairs pay for whole-output validation. If either
    result is unavailable the original consumer remains, preserving fallback.
    """
    kept, duplicates, items, reasons, verified = [], [], [], {}, set()
    for ref in references:
        sha = ref['input_set_sha256']
        try:
            old = metadata(root,cycle_id,ref,require_contract=False)
            if not REQUIRED_OUTPUTS <= old['completion']['outputs'].keys():
                # A declared legacy contract is incomparable, not a transient
                # failure. A new completion identity will trigger fresh discovery.
                reasons[sha] = 'contract_not_comparable'
                kept.append(ref)
                continue
            reason = 'no_comparable_replacement'
            replacement = None
            for new in items:
                why = replacement_reason(old,new)
                if why is not None:
                    if new['inputs']['build_id'] == old['inputs']['build_id']:
                        reason = why
                    continue
                for item in (new,old):
                    key = item['reference']['input_set_sha256']
                    if key not in verified:
                        validate(item,root)
                        verified.add(key)
                if derived_semantics(old) != derived_semantics(new):
                    reason = 'derived_semantics_differ'
                    continue
                replacement = new
                break
            if replacement is not None:
                duplicates.append(dict(reference=ref,replacement=replacement['reference']))
                reasons[sha] = 'redundant_later_consumer'
                continue
            items.append(old)
            reasons[sha] = reason
        except (CoverageReportError,OSError,ValueError,KeyError,TypeError):
            reasons[sha] = 'evidence_unproven'
        kept.append(ref)
    return dict(policy=POLICY,references=kept,duplicates=duplicates,reasons=reasons,
                retryable=any(reason == 'evidence_unproven' for reason in reasons.values()))
