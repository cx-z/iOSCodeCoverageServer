"""Completion-bound JVM source exclusions from original line tables and real counters."""

import base64
import hashlib
from pathlib import PurePosixPath
import xml.etree.ElementTree as ET

from .origins import SourceOrigins
from ioscoverage.analysis.mapping.jvm_source_non_executable import JVM_SUFFIXES,compiler_candidates

POLICY = 'android-source-classification/2'
REASONS = frozenset({'jacoco_zero_instruction_counter', 'compiler_proven_structural_line',
                     'compiler_proven_declaration'})


def classify(bundle, engine, evidence, exclusions, *, structure_path=None):
    """Keep syntax candidates unknown unless the complete measured method inventory maps.

    JaCoCo omits zero-counter methods/lines after its pinned filters. Original
    instructions independently distinguish such rows from missing LineNumberTable
    information. Flow-graph availability is irrelevant here; this is no history
    or equivalence proof. Read the large structure stream once without loading it.
    Unsupported physical coordinates veto syntax and zero-counter proofs alike.
    """
    origins = SourceOrigins(bundle, (engine/'class-metadata.tsv').read_text(), exclusions)
    selected = {name for name in origins.classes if origins.available(name)}
    counters, xml_classes = {}, set()
    for _, element in ET.iterparse(engine/'jacoco.xml', events=('end',)):
        if element.tag in ('sourcefile','package'):
            element.clear()
        if element.tag != 'class':
            continue
        owner = element.attrib['name']
        if owner in xml_classes or owner not in selected:
            raise ValueError('classification XML class inventory differs')
        xml_classes.add(owner)
        for method in element.findall('method'):
            key = owner, method.attrib['name'] + method.attrib['desc']
            counter = next(c for c in method.findall('counter') if c.attrib['type'] == 'INSTRUCTION')
            if key in counters:
                raise ValueError('classification duplicate XML method')
            counters[key] = int(counter.attrib['covered']) + int(counter.attrib['missed'])
        element.clear()
    methods, original_lines = {}, {}
    from .structure_storage import rows
    for row in rows(structure_path if structure_path is not None else engine/'method-structure.tsv'):
        fields = row.rstrip('\n').split('\t')
        if fields[0] not in ('M', 'I') or fields[1] not in selected:
            continue
        key = fields[1], base64.b64decode(fields[2], validate=True).decode()
        if fields[0] == 'M':
            if key in methods:
                raise ValueError('classification duplicate original method')
            methods[key] = [0, False]
        else:
            state = methods[key]
            if int(fields[3]) != state[0]:
                raise ValueError('classification original instruction gap')
            state[0] += 1
            line = int(fields[4])
            state[1] |= line > 0
            if line > 0:
                original_lines.setdefault(fields[1], set()).add(line)
    complete = {name: name in xml_classes for name in selected}
    for key, total in counters.items():
        if total and (key not in methods or not methods[key][1]):
            complete[key[0]] = False
    related, mapped, rejected = {}, set(), set()
    for name, entry in origins.classes.items():
        bindings = {(entry['source_root_id'], entry['source_path'])} if entry['source_status'] == 'bound' else set()
        bindings.update((v['source_root_id'], v['source_path']) for v in entry.get('source_mappings', {}).values()
                        if v['source_status'] == 'bound')
        for key in bindings:
            related.setdefault(key, set()).add(name)
        if not origins.available(name):
            rejected.update(bindings)
            continue
        try:
            for line in original_lines.get(name, ()):
                origin = origins.proof_origin(name, line)
                if origin and origin[0] != '@compiler':
                    mapped.add(origin)
        except (ValueError, KeyError):
            rejected.update(bindings)
    measured = {(line['source_root_id'], line['path'], line['line']) for line in evidence}
    files = []
    for key, source in sorted(origins.sources.items()):
        if key in rejected or not related.get(key) or not all(complete.get(c, False) for c in related[key]):
            continue
        content = bundle[source['archive_path']]
        if hashlib.sha256(content).hexdigest() != source['sha256']:
            raise ValueError('classification source snapshot differs')
        text = content.decode('utf-8')
        suffix = PurePosixPath(source['path']).suffix
        # Java's pre-lexical escapes can change physical line coordinates too;
        # original zero counters must not bypass the lexical fail-closed rule.
        if suffix not in JVM_SUFFIXES or (suffix == '.java' and '\\u' in text):
            continue
        candidates = compiler_candidates(source['path'], text)
        lines = {}
        for number in range(1, len(text.splitlines()) + 1):
            coordinate = (*key, number)
            if coordinate in measured:
                continue
            if coordinate in mapped:
                lines[number] = 'jacoco_zero_instruction_counter'
            elif number in candidates:
                lines[number] = candidates[number]
        if lines:
            files.append(dict(source_root_id=key[0], path=key[1], module_id=source['module_id'],
                              source_sha256=source['sha256'], lines=lines))
    return dict(schema_version=1, policy=POLICY, files=files)


def verified_lines(document, index, *, allow_legacy=False):
    """Rebind an optional completed sidecar to its exact immutable source inventory."""
    if not isinstance(document,dict):
        raise ValueError('invalid source classification document')
    if allow_legacy and document.get('schema_version') == 1 and document.get('policy') == 'android-source-classification/1':
        # Its raw same-Build counters remain independently valid. Version 1's
        # compiled exclusions cannot bypass the physical-coordinate veto in v2.
        return {}
    if document.get('schema_version') != 1 or document.get('policy') != POLICY:
        raise ValueError('unsupported source classification')
    if type(document['schema_version']) is not int or set(document) != {'schema_version','policy','files'} or not isinstance(document['files'],list):
        raise ValueError('invalid source classification schema')
    sources = {(s['source_root_id'], s['path']): s for s in index['files']}
    result,seen = {},set()
    for file in document['files']:
        if not isinstance(file,dict) or set(file) != {'source_root_id','path','module_id','source_sha256','lines'} or not isinstance(file['lines'],dict):
            raise ValueError('invalid source classification file')
        key = file['source_root_id'], file['path']
        if key in seen:
            raise ValueError('duplicate source classification file')
        seen.add(key)
        source = sources[key]
        if file['source_sha256'] != source['sha256'] or file['module_id'] != source['module_id']:
            raise ValueError('source classification binding differs')
        for number, reason in file['lines'].items():
            if type(number) is not int and (not isinstance(number,str) or not number.isascii() or not number.isdecimal() or str(int(number)) != number):
                raise ValueError('invalid source classification coordinate')
            number = int(number)
            coordinate = (*key, number)
            if number <= 0 or coordinate in result or reason not in REASONS:
                raise ValueError('invalid source classification line')
            result[coordinate] = reason
    return result
