"""Compiler-structure proofs, independent of exec indices and current hit counters."""

import base64
import struct
from pathlib import Path

POLICY = 'android-method-graph/3'


def methods(text):
    """Decode complete operands from text or a streamed immutable evidence file.

    Host evidence can exceed one GiB. File callers must not materialize both a
    complete Unicode string and splitlines list before decoding the same graph.
    """
    if isinstance(text, Path):
        with text.open(encoding='utf-8') as rows:
            return methods(rows)
    result = {}
    for row in (text.splitlines() if isinstance(text, str) else text):
        fields = row.rstrip('\n').split('\t')
        kind, owner, encoded = fields[:3]
        key = owner, base64.b64decode(encoded, validate=True).decode('utf-8')
        if kind == 'M' and len(fields) == 5:
            if key in result:
                raise ValueError('duplicate method structure')
            result[key] = dict(access=int(fields[3]), handlers=base64.b64decode(fields[4], validate=True), instructions=[], dependencies={}, edges=set(), reachable=set(), flow=False)
        elif kind == 'G' and key in result and len(fields) == 4:
            result[key]['flow_unavailable'] = fields[3]
        elif kind in ('D','R','E') and key in result:
            method = result[key]
            if kind == 'D' and len(fields) == 5:
                method['dependencies'].setdefault(int(fields[3]),set()).add(int(fields[4]))
            elif kind == 'E' and len(fields) == 6:
                method['edges'].add((int(fields[3]),int(fields[4]),fields[5]))
            elif kind == 'R' and len(fields) == 5 and fields[4] in ('0','1'):
                method['flow'] = True
                if fields[4] == '1': method['reachable'].add(int(fields[3]))
            else:
                raise ValueError('invalid method flow record')
        elif kind == 'I'  and len(fields) == 7 and key in result:
            index, line, operand, stack = int(fields[3]), int(fields[4]), base64.b64decode(fields[5], validate=True), int(fields[6])
            if index != len(result[key]['instructions']) or len(operand) < 4 or stack < -1:
                raise ValueError('invalid instruction structure')
            result[key]['instructions'].append(dict(line=line, operand=operand, stack=stack,
                                                    opcode=struct.unpack('>i', operand[:4])[0]))
        else:
            raise ValueError('invalid method structure record')
    return result


def prove(old, current, mapping, old_line, current_line):
    """Prove unchanged methods or dependency/control-closed measurement slices.

    The complete-method path preserves every operand and exception boundary.
    Changed methods use the helper's reaching-value graph and labeled normal/
    exception paths, with precise source/SMAP correspondence on retained nodes.
    """
    if old['access'] != current['access']:
        return None
    a, b = old['instructions'], current['instructions']
    if not a or not b:
        return None
    def equal(left, right):
        return len(left) == len(right) and all(x['operand'] == y['operand'] and
            x['stack'] == y['stack'] and x.get('origin',x['line']) is not None and mapping.get(y.get('origin',y['line'])) == x.get('origin',x['line'])
            for x, y in zip(left, right))
    if not any(i['line'] == old_line for i in a) or not any(i['line'] == current_line for i in b):
        return None
    if old['handlers'] == current['handlers'] and equal(a, b):
        return 'unchanged_method'
    from .flow_proof import prove as prove_flow
    return prove_flow(old,current,mapping,old_line,current_line)
