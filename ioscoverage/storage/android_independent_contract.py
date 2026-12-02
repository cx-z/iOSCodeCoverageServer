"""Versioned independent output duties, shared by readers and selection proofs."""


FORMAT = 'android-independent-raw/1'
RAW_OUTPUTS = frozenset(('inputs.json', 'summary.json', 'line-evidence.json',
    'source-classification.json', 'source-index.json', 'class-index.json',
    'build-chain.json', 'engine/class-metadata.tsv'))
LEGACY_OUTPUTS = RAW_OUTPUTS | {'formal-line-evidence.json', 'cumulative-line-coverage.json'}


def required_outputs(inputs):
    """Absent format means legacy full output; unknown contracts cannot prove reuse."""
    if 'independent_format' not in inputs:
        return LEGACY_OUTPUTS
    if inputs['independent_format'] != FORMAT:
        raise ValueError('unsupported Android independent format')
    return RAW_OUTPUTS


def validate_outputs(inputs, outputs):
    """Require raw duties and reject presentation output under the new contract."""
    if not required_outputs(inputs) <= outputs.keys():
        raise ValueError('incomplete Android independent outputs')
    if inputs.get('independent_format') == FORMAT and any(
            name in ('formal-line-evidence.json', 'cumulative-line-coverage.json')
            or name.startswith('build-source-files/') for name in outputs):
        raise ValueError('unexpected Android independent presentation output')
    graph = set(outputs) & {'engine/method-structure.tsv',
        'engine/method-structure.tsv.gz','engine/method-structure.tsv.storage.json'}
    if graph not in ({'engine/method-structure.tsv'},
            {'engine/method-structure.tsv.gz','engine/method-structure.tsv.storage.json'}):
        raise ValueError('incomplete Android independent graph')


def validate_snapshots(index, outputs):
    """Every frozen source needed by history must belong to the completion set."""
    if any('source-snapshots/'+source['sha256'] not in outputs for source in index['files']):
        raise ValueError('incomplete Android independent source snapshots')
