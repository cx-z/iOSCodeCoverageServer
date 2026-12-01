"""Direct, module/root-isolated source correspondence for compiler instruction origins."""

import json
from .publication import identity


class SourceCorrespondence:
    """Own lazy file mappings for one independent old/current Build comparison."""

    def __init__(self,old_bundle,current_bundle,map_source,renames=None):
        self.old,self.current = old_bundle,current_bundle
        self.old_sources = {(s['source_root_id'],s['path']):s for s in json.loads(old_bundle['source-index.json'])['files']}
        self.current_sources = {(s['source_root_id'],s['path']):s for s in json.loads(current_bundle['source-index.json'])['files']}
        self.old_roots = {r['source_root_id']:r for r in json.loads(old_bundle['source-index.json'])['roots']}
        self.current_roots = {r['source_root_id']:r for r in json.loads(current_bundle['source-index.json'])['roots']}
        self.maps = {}
        self.renames = renames or {}
        self.old_keys = {}
        self.map_source = map_source
        self._mapping_digest = None

    def get(self,origin,default=None):
        """Map only identical root/path/module identities, with fixed-source uniqueness proof."""
        if origin is None:
            return default
        if len(origin) == 4 and origin[0] == '@compiler':
            return origin
        root,path,number = origin
        key = root,path
        if root not in self.current_roots:
            return default
        if key not in self.maps:
            # This invocation owns append-only mappings; a new source pair changes identity.
            self._mapping_digest = None
            historical = (root,self.renames.get(path,path)) if self.current_roots[root]['kind']=='main' else key
            self.old_keys[key] = historical
            a,b = self.old_sources.get(historical),self.current_sources.get(key)
            if not a or not b or a['module_id'] != b['module_id'] or self.old_roots[root]['kind'] != self.current_roots[root]['kind']:
                self.maps[key] = {}
            else:
                old = self.old[a['archive_path']].decode('utf-8')
                current = self.current[b['archive_path']].decode('utf-8')
                self.maps[key] = self.map_source(old,current)[0]
        line = self.maps[key].get(number)
        return (*self.old_keys[key],line) if line is not None else default

    def digest(self):
        """Bind every consulted fixed-source pair and its explicit one-to-one mapping."""
        if self._mapping_digest is None:
            self._mapping_digest = identity([dict(root=r,path=p,mapping=sorted(m.items()),old=self.old_sources.get(self.old_keys[(r,p)]),historical_path=self.old_keys[(r,p)][1],
                                  current=self.current_sources.get((r,p))) for (r,p),m in sorted(self.maps.items())])
        return self._mapping_digest
