"""Publish staged fixed roles before an independent may reference them."""

from pathlib import Path
import tempfile

from ioscoverage.storage.android_fixed_contract import (FORMAT,REFERENCE,is_fixed_output,
    fixed_inputs,object_directory,validate_roles,resolve)
from .publication import identity,file_identity,write,publish,sync_result


def externalize(store, staging, inputs):
    """Reuse exact completed bytes or publish a new immutable same-Build object.

    The existing worker/runtime lease excludes concurrent writers. All state is
    invocation-local. Unknown interrupted objects/staging are retained, never
    repaired or retired. Reuse revalidates and re-fsyncs before dependent success.
    """
    destination = object_directory(store,inputs)
    roles = {p.relative_to(staging).as_posix():file_identity(p) for p in staging.rglob('*')
             if p.is_file() and is_fixed_output(p.relative_to(staging).as_posix())}
    if not destination.exists():
        temporary = Path(tempfile.mkdtemp(prefix='fixed-',dir=staging))
        for name in roles:
            target = temporary/name
            target.parent.mkdir(parents=True,exist_ok=True)
            (staging/name).rename(target)
        write(temporary/'inputs.json',fixed_inputs(inputs))
        validate_roles(store,temporary,{**roles,'inputs.json':file_identity(temporary/'inputs.json')})
        # Full logical verification precedes publishing even the fixed object.
        from .structure_storage import rows
        for _ in rows(temporary/'engine/method-structure.tsv'):
            pass
        publish(temporary,destination,'fixed_input_sha256',identity(fixed_inputs(inputs)))
    ref = dict(format=FORMAT,fixed_input_sha256=identity(fixed_inputs(inputs)),
               completion=file_identity(destination/'complete.json'))
    write(staging/REFERENCE,ref)
    resolved = resolve(store,staging,inputs,{REFERENCE:file_identity(staging/REFERENCE)})
    if resolved['outputs'] != roles:
        raise ValueError('same Android fixed inputs produced different bytes')
    sync_result(destination)
    # Only new private mirrors may disappear. Old publications are never edited.
    for name in roles:
        path = staging/name
        if path.exists():
            path.unlink()
    return resolved
