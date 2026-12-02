"""Exercise raw/1 failure and recovery through formal storage and extension transport."""

import hashlib
import uuid
from types import SimpleNamespace

from ioscoverage.analysis.android.publication import identity,publish,write
from ioscoverage.analysis.android.source_classification import POLICY
from ioscoverage.storage.android_independent_contract import FORMAT
from tests.server import test_android_formal_fallback as formal
import unittest


class AndroidRawFormalFallbackTests(unittest.TestCase):
    def test_raw_completion_failure_keeps_formal_green_partial_red_and_recovers(self):
        """Real loader failure falls back with full SHA, then reads repaired raw/1 bytes."""
        f = formal.AndroidFormalFallbackTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        store,cycle,build = f.disk.store,f.disk.cycle_id,f.disk.build_id
        source = f.h.f.projector.repository.source(f.h.diff['head_sha'],'Model.java')
        source_sha = hashlib.sha256(source.encode()).hexdigest()
        inputs = dict(f.current['inputs'],independent=True,independent_format=FORMAT,
            historical_evidence=[],history_policy='fixture',engine=dict(jacoco_version='0.8.16'),
            runs=[dict(id=str(uuid.uuid4()),cycle_id=cycle,build_id=build,
                metadata_sha256='a'*64,payload_sha256='b'*64,payload_size=1)])
        rows = [dict(row,path=path) for (path,_),row in f.current['payload']['lines'].items()]
        staging = store.analysis_root/'raw-fixture'
        staging.mkdir()
        outputs = {'inputs.json':inputs,'summary.json':dict(completed_at='fixture'),
            'line-evidence.json':dict(lines=rows),
            'source-index.json':dict(roots=[dict(kind='main',source_root_id='main')],files=[
                dict(path='Model.java',source_root_id='main',module_id=':app',sha256=source_sha)]),
            'class-index.json':dict(classes=[]),'build-chain.json':{},
            'source-classification.json':dict(schema_version=1,policy=POLICY,files=[])}
        for name,value in outputs.items():
            write(staging/name,value)
        (staging/'engine').mkdir()
        graph = staging/'engine/method-structure.tsv'
        graph.write_bytes(b'fixture graph output')
        (staging/'engine/class-metadata.tsv').write_bytes(b'fixture metadata output')
        (staging/'source-snapshots').mkdir()
        (staging/'source-snapshots'/source_sha).write_text(source)
        destination = store.analysis_root/'android-build'/cycle/build/identity(inputs)
        publish(staging,destination,'cycle_input_set_sha256',identity(inputs))
        graph = destination/'engine/method-structure.tsv'
        raw = graph.read_bytes()
        f.h.resolver.report_store = SimpleNamespace(get_report=store.get_report,
            get_mr_report_snapshot=store.get_mr_report_snapshot,
            get_mr_evidence_references=store.get_mr_evidence_references,get_mr_evidence=store.get_mr_evidence)
        healthy = f.resolve_file()
        self.assertEqual(healthy[2]['evidence']['input_set_sha256'],identity(inputs))
        for version,failure in (('124','missing'),('125','corrupt')):
            if failure == 'missing':
                graph.unlink()
            else:
                graph.write_bytes(b'broken graph output')
            fallback = f.resolve_file(version)
            self.assertEqual((fallback[2]['state'],fallback[3]['state']),('covered','uncovered'))
            self.assertEqual(fallback[2]['evidence']['input_set_sha256'],f.disk.cycle_sha)
            self.assertEqual(fallback[2]['evidence']['export_sha256'],
                hashlib.sha256((f.directory/'line-evidence.json').read_bytes()).hexdigest())
            graph.write_bytes(raw)
        self.assertEqual(f.resolve_file('126'),healthy)
