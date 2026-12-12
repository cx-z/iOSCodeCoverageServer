"""Publish staged fixed roles before an independent may reference them."""

import hashlib
import json
from pathlib import Path
import tempfile

from ioscoverage.storage.android_fixed_contract import (FORMAT,REFERENCE,is_fixed_output,
    fixed_inputs,object_directory,validate_roles,resolve,resolve_object,GRAPH_OUTPUTS)
from .publication import encoded,identity,file_identity,write,publish,sync_result
from .fixed_graph_clone import clone_matching_graph, GZIP_ROLE, DESCRIPTOR_ROLE


BUNDLE_INDEX_ROLES = ('source-index.json','class-index.json','build-chain.json')


def _bundle_role_identities(bundle):
    """Derive the exact would-be staged bytes from this invocation's bundle."""
    roles = {}
    source_index = json.loads(bundle['source-index.json'])
    for name in BUNDLE_INDEX_ROLES:
        content = source_index if name == 'source-index.json' else json.loads(bundle[name])
        canonical = encoded(content)
        digest = hashlib.sha256(canonical)
        digest.update(b'\n')
        roles[name] = dict(size=len(canonical)+1,sha256=digest.hexdigest())
    for source in source_index['files']:
        payload = bundle[source['archive_path']]
        digest = hashlib.sha256(payload).hexdigest()
        if digest != source['sha256']:
            raise ValueError('Android bundle snapshot bytes differ')
        roles['source-snapshots/'+digest] = dict(size=len(payload),sha256=digest)
    return roles


def lookup(store, inputs):
    """Return only a fully verified durable exact object; reject partial/damaged ones."""
    destination = object_directory(store,inputs)
    if not destination.exists():
        return None
    ref = dict(format=FORMAT,fixed_input_sha256=identity(fixed_inputs(inputs)),
               completion=file_identity(destination/'complete.json'))
    resolved = resolve_object(store,inputs,ref)
    sync_result(destination)
    return resolved


def externalize(store, staging, inputs, *, external_graph=None, bundle=None, clone_diagnostics=None):
    """Reuse exact completed bytes or publish a new immutable same-Build object.

    The existing worker/runtime lease excludes concurrent writers. All state is
    invocation-local. Unknown interrupted objects/staging are retained, never
    repaired or retired. Reuse revalidates and re-fsyncs before dependent success.
    """
    if clone_diagnostics is None:
        clone_diagnostics = {}
    clone_diagnostics.update(outcome='failure', rejected_candidates=0)
    destination = object_directory(store,inputs)
    roles = {p.relative_to(staging).as_posix():file_identity(p) for p in staging.rglob('*')
             if p.is_file() and is_fixed_output(p.relative_to(staging).as_posix())}
    bundle_roles = {}
    if external_graph is not None:
        # Use the exact pinned object. Check every omitted bundle byte without
        # writing private mirrors, and still compare the fresh helper metadata.
        if bundle is not None:
            bundle_roles = _bundle_role_identities(bundle)
            if any(name in BUNDLE_INDEX_ROLES or name.startswith('source-snapshots/') for name in roles):
                raise ValueError('Android external bundle has staged mirrors')
        if (any(name.startswith('engine/method-structure.') for name in roles)
                or {**roles, **bundle_roles} != {k:v for k,v in external_graph['outputs'].items() if k not in GRAPH_OUTPUTS}):
            raise ValueError('Android external fixed staging roles differ')
    elif not destination.exists():
        temporary = Path(tempfile.mkdtemp(prefix='fixed-',dir=staging))
        for name in roles:
            target = temporary/name
            target.parent.mkdir(parents=True,exist_ok=True)
            (staging/name).rename(target)
        write(temporary/'inputs.json',fixed_inputs(inputs))
        validate_roles(store,temporary,{**roles,'inputs.json':file_identity(temporary/'inputs.json')})
        clone_matching_graph(store, destination.parent, temporary, roles[GZIP_ROLE], clone_diagnostics)
        # Bind the exact bytes consumed by the full logical proof before publication.
        from .structure_storage import rows
        for _ in rows(temporary/'engine/method-structure.tsv', expected_physical={
            'gzip': roles[GZIP_ROLE], 'descriptor': roles[DESCRIPTOR_ROLE],
        }):
            pass
        publish(temporary,destination,'fixed_input_sha256',identity(fixed_inputs(inputs)))
    ref = (external_graph['reference'] if external_graph is not None else
           dict(format=FORMAT,fixed_input_sha256=identity(fixed_inputs(inputs)),
                completion=file_identity(destination/'complete.json')))
    write(staging/REFERENCE,ref)
    resolved = resolve(store,staging,inputs,{REFERENCE:file_identity(staging/REFERENCE)})
    expected = {**roles,**bundle_roles,**{k:v for k,v in external_graph['outputs'].items() if k in GRAPH_OUTPUTS}} if external_graph is not None else roles
    if external_graph is not None and resolved != external_graph:
        raise ValueError('Android external graph dependency changed')
    if resolved['outputs'] != expected:
        raise ValueError('same Android fixed inputs produced different bytes')
    sync_result(destination)
    # Only new private mirrors may disappear. Old publications are never edited.
    for name in roles:
        path = staging/name
        if path.exists():
            path.unlink()
    if clone_diagnostics['outcome'] == 'failure':
        clone_diagnostics['outcome'] = 'exact_reuse'
    return resolved
