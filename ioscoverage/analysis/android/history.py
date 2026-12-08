"""Apply independently completed historical compiler proofs to current obligations."""

import copy
import json
import subprocess
import tempfile
from pathlib import Path

from ioscoverage.analysis.diff.git_diff_parser import GitFileStatus, parse_unified_zero_patch
from ioscoverage.analysis.mapping.source_region import build_file_line_mapping
from ioscoverage.analysis.mapping.mr_lines import verified_line_mapping
from .structure import methods, prove, POLICY


def source_mapping(old, current):
    """Use Git unchanged hunks plus all-optimal-alignment uniqueness over frozen bytes."""
    if old == current:
        return {i:i for i in range(1,len(current.splitlines())+1)}, set()
    with tempfile.TemporaryDirectory(prefix='android-history-') as temporary:
        before, after = Path(temporary)/'old', Path(temporary)/'new'
        before.write_text(old,encoding='utf-8'); after.write_text(current,encoding='utf-8')
        completed = subprocess.run(['git','diff','--no-index','--no-ext-diff','--no-textconv','--no-color','--unified=0',str(before),str(after)],
                                   capture_output=True,text=True,timeout=20)
        if completed.returncode != 1:
            raise ValueError('fixed snapshot diff failed')
        change = parse_unified_zero_patch(completed.stdout,[GitFileStatus('M','source','source',None)])[0]
        mapping = build_file_line_mapping('source',old,current,change).current_to_historical_lines
        return verified_line_mapping(old,current,mapping)


def inherit(bundle, evidence, structure_text, historical, metadata_text, exclusions=(), repository=None, current_sha=None):
    """Keep current counters; resolve every missed contributor with independent proof.

    History never changes the denominator, class IDs or counters. Decisions bind
    source Build/commit, raw input/completion, policy and exact mapping identity.
    Normalized contributor origins bind each source independently; unrelated SMAP
    changes are not a whole-class veto. Nontrivial inline coordinates still need
    their own cross-source proof. MR full-line history has a separate contract.
    """
    from .origins import SourceOrigins
    from .correspondence import SourceCorrespondence
    result = copy.deepcopy(evidence)
    current_methods = methods(structure_text)
    current_origins = SourceOrigins(bundle,metadata_text,exclusions)
    def bind(methods_by_key,origins):
        cache = {}
        for (name,method),structure in methods_by_key.items():
            for instruction in structure['instructions']:
                key = name,instruction['line']
                if key not in cache:
                    try:
                        cache[key] = origins.proof_origin(*key)
                    except (ValueError,KeyError):
                        cache[key] = None
                instruction['origin'] = cache[key]
    bind(current_methods,current_origins)
    prepared = []
    for entry in historical:
        directory = entry['directory']
        from ioscoverage.storage.reports import CoverageReportStore
        from ioscoverage.storage.android_fixed_contract import resolve as resolve_fixed
        store = CoverageReportStore(directory.parents[3],None)
        inputs = store._load_json(directory/'inputs.json')
        complete = store._validate_result_directory(directory,'complete.json','cycle_input_set_sha256',entry['input_sha'])
        from .publication import file_identity
        if file_identity(directory/'complete.json')['sha256'] != entry['completion_sha']:
            raise ValueError('historical completion differs')
        fixed = resolve_fixed(store,directory,inputs,complete['outputs'])['directory']
        old_bundle = {name:(fixed/name).read_bytes() for name in ('source-index.json','class-index.json')}
        for source in json.loads(old_bundle['source-index.json'])['files']:
            old_bundle[source['archive_path']] = (fixed/'source-snapshots'/source['sha256']).read_bytes()
        old_methods = methods(fixed/'engine/method-structure.tsv')
        from ioscoverage.storage.android_raw import load as load_raw
        old_raw = load_raw(directory/'line-evidence.json',inputs,expected=complete['outputs']['line-evidence.json'])
        old_origins = SourceOrigins(old_bundle,(fixed/'engine/class-metadata.tsv').read_text(),
                                   old_raw.get('instrumentation_exclusions',[]))
        bind(old_methods,old_origins)
        old_lines = {(l['source_root_id'],l['path'],l['line']):l for l in old_raw['lines']}
        from .renames import unique_paths
        renames = unique_paths(repository,entry['git_sha'],current_sha) if repository is not None else {}
        prepared.append((entry,old_methods,old_origins,old_lines,SourceCorrespondence(old_bundle,bundle,source_mapping,renames)))
    for line in result:
        if line['state'] == 'covered':
            continue
        key = line['source_root_id'],line['path'],line['line']
        decisions,attempts = [],[]
        for contributor in line['contributors']:
            if contributor['missed'] == 0:
                continue
            method_key = contributor['class_name'],contributor['method']
            found = None
            for entry,old_methods,old_origins,old_lines,mapping in prepared:
                if method_key not in old_methods or method_key not in current_methods:
                    continue
                name = method_key[0]
                old_class,current_class = old_origins.classes[name],current_origins.classes[name]
                if old_class.get('module_id') != current_class.get('module_id'):
                    continue
                mapped = mapping.get(key)
                old_line = old_lines.get(mapped)
                if not old_line:
                    continue
                candidates = [c for c in old_line['contributors'] if (c['class_name'],c['method']) == method_key
                              and c['covered'] > 0 and c['missed'] == 0
                              and c['covered'] == contributor['covered']+contributor['missed']]
                for old in candidates:
                    proof = prove(old_methods[method_key],current_methods[method_key],mapping,old['original_line'],contributor['original_line'])
                    if proof:
                        found = dict(policy=POLICY,proof=proof,build_id=entry['build_id'],git_sha=entry['git_sha'],
                            input_set_sha256=entry['input_sha'],completion_sha256=entry['completion_sha'],
                            mapping_sha256=mapping.digest(),source_root_id=key[0],path=key[1],
                            historical_line=old_line['line'],historical_path=mapped[1],class_name=method_key[0],method=method_key[1])
                        break
                if found:
                    break
            attempts.append(dict(class_name=method_key[0],method=method_key[1],
                resolution=found or dict(policy=POLICY,reason='no_applicable_compiler_proof')))
            if found is None:
                break
            decisions.append(found)
        else:
            if decisions:
                line['state'] = 'covered'
                line['historical_evidence'] = decisions
        if attempts:
            line['history_resolutions'] = attempts
    return result


def publish_snapshots(staging,bundle):
    """Retain exact source bytes under digest names for independent future proofs."""
    directory = staging/'source-snapshots'
    directory.mkdir()
    for source in json.loads(bundle['source-index.json'])['files']:
        destination = directory/source['sha256']
        if not destination.exists():
            destination.write_bytes(bundle[source['archive_path']])
