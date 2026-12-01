"""Bounded dependency/control slices over locked-helper instruction graph evidence."""

from collections import defaultdict
import struct

# These instructions cannot throw, access heap, resolve symbols or transfer control.
PURE = (set(range(0,18)) | set(range(21,26)) | set(range(54,59)) |
        set(range(87,108)) | set(range(116,153)))
THROWING = set(range(46,54)) | set(range(79,87)) | {18,108,109,112,113} | set(range(178,196)) | {197}
MAX_SLICE_NODES = 20000
MAX_SLICE_EDGES = 200000


def operand(instruction):
    """Normalize only jump destinations; their labeled graph edges remain mandatory."""
    raw, opcode = instruction['operand'], instruction['opcode']
    if opcode in set(range(153,170)) | {198,199,200,201}:
        return raw[:4]
    if opcode == 170:
        return raw[:12]  # switch bounds; case/default destinations live on graph edges
    if opcode == 171:
        count = struct.unpack('>i',raw[8:12])[0]
        return raw[:4]+raw[8:12]+b''.join(raw[12+i*8:16+i*8] for i in range(count))
    return raw


def coordinate(instruction):
    """Use precise normalized SMAP origins when present, raw source lines otherwise."""
    return instruction.get('origin',instruction['line'])


def instruction_pairs(old,current,mapping):
    """Pair complete instruction groups only through proven one-to-one source origins."""
    left,right = defaultdict(list),defaultdict(list)
    for i,node in enumerate(old['instructions']):
        if coordinate(node) is not None:
            left[coordinate(node)].append(i)
    for i,node in enumerate(current['instructions']):
        origin = coordinate(node)
        if origin is not None and mapping.get(origin) is not None:
            right[mapping.get(origin)].append(i)
    pairs = {}
    for origin,positions in right.items():
        historical = left.get(origin,())
        if len(positions) != len(historical):
            continue
        if all(operand(old['instructions'][a]) == operand(current['instructions'][b]) and
               old['instructions'][a]['stack'] == current['instructions'][b]['stack']
               for a,b in zip(historical,positions)):
            pairs.update(zip(positions,historical))
    return pairs


def _slice(method,targets):
    """Retain reaching values, ancestor control/effects and every labeled relevant path.

    Pure unrelated assignments may disappear from this proof graph only because
    ASM reaching-value evidence proves that no retained node consumes them.
    Branches, effects and ordered catch edges never disappear. Paths leaving all
    target ancestors use a distinct exit node, preserving guarded reachability.
    """
    count = len(method['instructions'])
    if count > MAX_SLICE_NODES or not method.get('flow') or not targets <= method['reachable']:
        return None
    successors,predecessors = defaultdict(set),defaultdict(set)
    for a,b,kind in method['edges']:
        if kind.startswith('catch:') and method['instructions'][a]['opcode'] not in THROWING:
            continue
        successors[a].add((b,kind)); predecessors[b].add(a)
    ancestors,queue = set(targets),list(targets)
    while queue:
        for parent in predecessors[queue.pop()]:
            if parent not in ancestors:
                ancestors.add(parent); queue.append(parent)
    if 0 not in ancestors:
        return None
    kept = set(targets) | {i for i in ancestors if method['instructions'][i]['opcode'] not in PURE}
    queue = list(kept)
    while queue:
        for dependency in method['dependencies'].get(queue.pop(),()):
            if dependency not in ancestors:
                return None
            if dependency not in kept:
                kept.add(dependency); queue.append(dependency)
    # Entry remains explicit even when it is an unrelated pure initialization.
    # A synthetic root bypasses it without claiming that initialization equivalent.
    def destinations(start):
        pending = [(start,())]; seen = set(); result = set()
        while pending:
            node,kinds = pending.pop()
            if (node,kinds) in seen:
                continue
            seen.add((node,kinds))
            if len(seen) > MAX_SLICE_EDGES:
                return None
            if node not in ancestors:
                result.add((-1,kinds)); continue
            if node in kept:
                result.add((node,kinds)); continue
            for target,kind in successors[node]:
                # Skipped pure instructions have exactly one normal edge. Catch
                # edges (even on pure nodes) make the node semantically relevant.
                if kind != 'next':
                    return None
                pending.append((target,kinds))
            if not successors[node]:
                result.add((-1,kinds))
        return result
    edges = set()
    entry = destinations(0)
    if entry is None:
        return None
    edges.update((-2,b,kinds) for b,kinds in entry)
    for node in kept:
        for target,kind in successors[node]:
            resolved = destinations(target)
            if resolved is None:
                return None
            edges.update((node,b,(kind,)+kinds) for b,kinds in resolved)
        if not successors[node]:
            edges.add((node,-1,('return',)))
        if len(edges) > MAX_SLICE_EDGES:
            return None
    dependencies = {(i,d) for i in kept for d in method['dependencies'].get(i,())}
    return kept,edges,dependencies


def prove(old,current,mapping,old_line,current_line):
    """Require a bijection of target, data dependencies and contracted labeled CFG."""
    old_targets = {i for i,n in enumerate(old['instructions']) if n['line'] == old_line}
    new_targets = {i for i,n in enumerate(current['instructions']) if n['line'] == current_line}
    if not old_targets or not new_targets:
        return None
    pairs = instruction_pairs(old,current,mapping)
    a,b = _slice(old,old_targets),_slice(current,new_targets)
    if a is None or b is None or not b[0] <= pairs.keys():
        return None
    translate = lambda i:pairs[i] if i >= 0 else i
    if {pairs[i] for i in b[0]} != a[0] or {pairs[i] for i in new_targets} != old_targets:
        return None
    if {(translate(i),translate(j),kind) for i,j,kind in b[1]} != a[1]:
        return None
    if {(pairs[i],pairs[j]) for i,j in b[2]} != a[2]:
        return None
    return 'dependency_control_slice'
