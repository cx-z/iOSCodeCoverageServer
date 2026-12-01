"""One frozen class/source inventory's exact SourceFile/SMAP origin resolver."""

import base64
import hashlib
import json
from pathlib import PurePosixPath
from .smap import kotlin_map


class SourceOrigins:
    """Request-confined source bindings shared by line normalization and compiler proofs."""

    def __init__(self,bundle,metadata_text,exclusions):
        self.bundle = bundle
        self.classes = {c['name']:c for c in json.loads(bundle['class-index.json'])['classes']}
        self.sources = {(s['source_root_id'],s['path']):s for s in json.loads(bundle['source-index.json'])['files']}
        self.exclusions = set(exclusions)
        self.metadata,self.line_counts = {},{}
        for row in metadata_text.splitlines():
            name,source,smap = row.split('\t')
            if name not in self.classes or name in self.metadata:
                raise ValueError('helper metadata class mismatch')
            source = base64.b64decode(source,validate=True).decode()
            smap = base64.b64decode(smap,validate=True).decode()
            files,mapping = kotlin_map(smap) if self.available(name) else ({},{})
            self.metadata[name] = source,files,mapping,hashlib.sha256(smap.encode()).hexdigest()
        if self.metadata.keys() != self.classes.keys():
            raise ValueError('helper metadata inventory incomplete')

    def available(self,name):
        """Keep external and intrinsic-excluded classes out of source evidence."""
        return self.classes[name]['source_status'] in ('bound','inline/no_source') and name not in self.exclusions

    def resolve(self,name,line,source=None):
        """Return an exact bound root/path/line or an explicit external origin."""
        entry = self.classes[name]
        if not self.available(name):
            return None
        filename,files,mapping,smap_sha = self.metadata[name]
        if source is not None and source != filename or entry['source_status']=='bound' and PurePosixPath(entry['source_path']).name != filename:
            raise ValueError('helper source mismatch')
        key = entry['source_root_id'],entry['source_path']
        if line in mapping:
            file_id,line = mapping[line]
            file,path = files[file_id]
            if 'source_mappings' in entry:
                binding = entry['source_mappings'][str(file_id)]
                if binding['source_status'] != 'bound':
                    return None
                candidates = {(binding['source_root_id'],binding['source_path'])}
            else:
                candidates = {(c['source_root_id'],c['source_path']) for c in self.classes.values()
                    if c['source_status']=='bound' and c['name']==path and PurePosixPath(c['source_path']).name==file}
                if not candidates and file==filename and (path==name or path==file):
                    candidates = {key}
            if len(candidates)!=1:
                raise ValueError('SMAP source is absent or ambiguous')
            key = next(iter(candidates))
        elif entry['source_status']=='inline/no_source':
            raise ValueError('mixed inline class has no mapping for executable row')
        if key not in self.line_counts:
            self.line_counts[key] = len(self.bundle[self.sources[key]['archive_path']].decode('utf-8').splitlines())
        if not 1<=line<=self.line_counts[key]:
            raise ValueError('source coordinate outside fixed snapshot')
        return (*key,line)

    def proof_origin(self,name,line):
        """Keep compiler-only scaffolding distinct from readable source evidence.

        No-line prologues and Kotlin's locked FakeKt line-1 intrinsic have no
        source text. Their exact instructions/graph must still correspond; they
        never create a report source line or a positive text mapping.
        """
        if line<=0:
            return ('@compiler','no_line',0,'graph/3')
        source,files,mapping,sha = self.metadata[name]
        if line in mapping:
            file_id,number = mapping[line]
            if files[file_id] == ('fake.kt','kotlin/jvm/internal/FakeKt') and number == 1 and 'kotlin/jvm/internal/FakeKt' not in self.classes:
                return ('@compiler','kotlin/FakeKt',1,'graph/3')
        return self.resolve(name,line)
