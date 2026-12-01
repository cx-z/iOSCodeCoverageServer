"""Full Build source inspection, kept separate from the actual MR diff denominator."""

import hashlib
import json
from .publication import encoded,write
from ioscoverage.analysis.mapping.source_non_executable import non_executable_lines


def publish_sources(staging,bundle,evidence,compiled_exclusions=None):
    """Keep root/path identities distinct and expose only proven instruction states."""
    sources = json.loads(bundle['source-index.json'])
    by_line = {(line['source_root_id'],line['path'],line['line']):line for line in evidence}
    compiled = {}
    for (root,path,number),reason in (compiled_exclusions or {}).items():
        compiled.setdefault((root,path),{})[number] = reason
    directory = staging / 'build-source-files'
    directory.mkdir()
    files = []
    for source in sources['files']:
        root,path = source['source_root_id'],source['path']
        file_id = hashlib.sha256(encoded(['android-build-source',root,path])).hexdigest()
        lines = []
        counts = dict(covered=0,uncovered=0,unknown=0,not_measurable=0)
        content = bundle[source['archive_path']].decode('utf-8')
        excluded = non_executable_lines(path,content)
        excluded.update(compiled.get((root,path),{}))
        for number,text in enumerate(content.splitlines(),1):
            item = by_line.get((root,path,number))
            state = item['state'] if item else 'not_measurable' if number in excluded else 'unknown'
            counts[state] += 1
            lines.append(dict(coverage_engine='jacoco',new_line_number=number,source_text=text,
                source_text_sha256=hashlib.sha256(text.encode()).hexdigest(),state=state,
                reason='compiler_proven_history' if item and item.get('historical_evidence') else 'all_instructions_hit' if state == 'covered' else 'missed_instructions' if item else excluded.get(number,'no_measurable_mapping'),
                instruction_evidence=item))
        file = dict(file_id=file_id,source_root_id=root,repo_relative_path=path,kind='build_source',
            source_sha256=source['sha256'],module_id=source['module_id'],measurable=counts['covered']+counts['uncovered'],**counts)
        write(directory / (file_id+'.json'),dict(file=file,lines=lines))
        files.append(file)
    return files
