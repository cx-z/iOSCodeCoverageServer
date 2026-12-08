"""External raw fallback keeps the real resolver and extension transport contract."""

import hashlib
import json
import shutil
import uuid
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from ioscoverage.analysis.android.publication import identity,publish,write,file_identity,reference
from ioscoverage.analysis.android.source_classification import POLICY
from ioscoverage.storage.android_formal_contract import FORMAT,FIXED_FORMAT,is_fixed_output,has_fixed_reference
from ioscoverage.storage.android_independent_contract import FORMAT as RAW_FORMAT
from ioscoverage.storage.reports import CoverageReportError
from ioscoverage.lifecycle.cleanup import _FixedAnalysisState
from tests.server import test_android_formal_fallback as formal


class AndroidExternalRawFallbackTests(unittest.TestCase):
    def test_actual_raw_identity_partial_red_and_bound_dependency_rejection(self):
        """Fallback uses external raw identity; its loss cannot leave a fake valid report."""
        f = formal.AndroidFormalFallbackTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        store,cycle,build = f.disk.store,f.disk.cycle_id,f.disk.build_id
        source = f.h.f.projector.repository.source(f.h.diff['head_sha'],'Model.java')
        sha = hashlib.sha256(source.encode()).hexdigest()
        inputs = dict(f.current['inputs'],independent=True,independent_format=RAW_FORMAT,
            historical_evidence=[],history_policy='android-method-graph/3',engine=dict(jacoco_version='0.8.16'),
            runs=[dict(id=str(uuid.uuid4()),cycle_id=cycle,build_id=build,
                metadata_sha256='a'*64,payload_sha256='b'*64,payload_size=1)])
        staged = store.analysis_root/'external-raw-fixture'
        staged.mkdir()
        outputs = {'inputs.json':inputs,'summary.json':dict(completed_at='2026-01-01T00:00:00Z'),
            'line-evidence.json':dict(lines=[dict(row,path=path) for (path,_),row in f.current['payload']['lines'].items()]),
            'source-index.json':dict(roots=[dict(kind='main',source_root_id='main')],files=[
                dict(path='Model.java',source_root_id='main',module_id=':app',sha256=sha)]),
            'class-index.json':dict(classes=[]),'build-chain.json':{},
            'source-classification.json':dict(schema_version=1,policy=POLICY,files=[dict(
                source_root_id='main',path='Model.java',module_id=':app',source_sha256=sha,
                lines={'1':'compiler_proven_declaration'})])}
        for name,value in outputs.items():write(staged/name,value)
        (staged/'engine').mkdir()
        (staged/'engine/method-structure.tsv').write_bytes(b'fixture')
        (staged/'engine/class-metadata.tsv').write_bytes(b'fixture')
        (staged/'source-snapshots').mkdir()
        (staged/'source-snapshots'/sha).write_text(source)
        raw = store.analysis_root/'android-build'/cycle/build/identity(inputs)
        publish(staged,raw,'cycle_input_set_sha256',identity(inputs))
        inputs = dict(inputs,independent=False,formal_format=getattr(self,'formal_format',FORMAT),current_raw=dict(build_id=build,
            input_set_sha256=raw.name,completion=file_identity(raw/'complete.json'),export=file_identity(raw/'line-evidence.json')))
        new_sha = identity(inputs)
        stage = store.analysis_root/'external-formal-fixture'
        shutil.copytree(f.directory,stage)
        (stage/'complete.json').unlink()
        (stage/'line-evidence.json').unlink()
        for name in ('inputs.json','summary.json'):
            if (stage/name).exists():(stage/name).unlink()
        write(stage/'inputs.json',inputs)
        summary = dict(json.loads((f.directory/'summary.json').read_bytes()),cycle_input_set_sha256=new_sha)
        write(stage/'summary.json',summary)
        write(stage/'commands.json',[])
        from ioscoverage.storage.android_formal_evidence import FORMATS as DELTA_FORMATS,OUTPUT,encode
        if inputs['formal_format'] in DELTA_FORMATS:
            raw_rows = outputs['line-evidence.json']['lines']
            write(stage/OUTPUT,encode(inputs,raw_rows,raw_rows))
        else:
            write(stage/'formal-line-evidence.json',dict(lines=[]))
        for name in ('source-index.json','class-index.json','build-chain.json','source-classification.json'):
            shutil.copyfile(raw/name,stage/name)
        (stage/'engine').mkdir()
        shutil.copyfile(raw/'engine/class-metadata.tsv',stage/'engine/class-metadata.tsv')
        if has_fixed_reference(inputs):
            for p in list(stage.rglob('*')):
                if p.is_file() and is_fixed_output(p.relative_to(stage).as_posix()):p.unlink()
        target = store.analysis_root/'cycle-coverage'/cycle/build/new_sha
        publish(stage,target,'cycle_input_set_sha256',new_sha)
        stage = store.analysis_root/'external-orchestration-fixture'
        stage.mkdir()
        write(stage/'summary.json',dict(completed_at=summary.get('completed_at','2026-01-01T00:00:00Z')))
        write(stage/'results.json',dict(cycle_coverage_result=reference(target,'cycle_input_set_sha256',new_sha)))
        publish(stage,store.analysis_root/'cycle-latest'/cycle/new_sha,'orchestration_input_sha256',new_sha)
        store.state_store = _FixedAnalysisState(dict(cycle_id=cycle,latest_success_generation=1,
            latest_success_current_build_id=build,latest_success_cycle_input_sha256=new_sha,
            latest_success_orchestration_sha256=new_sha))
        f.h.report = store.get_report(cycle)
        # Simulate discovery/selection unavailability, while the formal-bound
        # raw remains independently verifiable and the fallback still has facts.
        f.h.resolver.report_store = SimpleNamespace(get_report=store.get_report,
            get_mr_report_snapshot=store.get_mr_report_snapshot,get_mr_evidence_references=lambda *a:[],
            get_mr_evidence=lambda *a,**kw:[dict(build_id=build,payload=None,error='evidence_unavailable')])
        rows = f.resolve_file('731')
        self.assertEqual(rows[1]['state'],'not_measurable')
        self.assertEqual(rows[1]['reason'],'compiler_proven_declaration')
        self.assertEqual((rows[2]['state'],rows[3]['state']),('covered','uncovered'))
        self.assertEqual(rows[2]['evidence']['input_set_sha256'],raw.name)
        self.assertEqual(rows[2]['evidence']['export_sha256'],file_identity(raw/'line-evidence.json')['sha256'])
        # A02b keeps fixed data local to formal. Its external dependency is the
        # canonical raw, not a second scan of independent's copied fixed data.
        graph = raw/'engine/method-structure.tsv'
        graph_bytes = graph.read_bytes()
        graph.unlink()
        if has_fixed_reference(inputs):
            with self.assertRaises(CoverageReportError):store.get_report(cycle)
            graph.write_bytes(graph_bytes)
        with patch.object(store,'_validate_result_directory',wraps=store._validate_result_directory) as checked:
            self.assertEqual(f.resolve_file('733'),rows)
            self.assertEqual(f.resolve_file('733'),rows)
            self.assertFalse(any('android-build' in call.args[0].parts for call in checked.call_args_list))
        if inputs['formal_format'] == FORMAT:
            f.h.resolver.report_store = SimpleNamespace(get_report=store.get_report,
                get_mr_report_snapshot=store.get_mr_report_snapshot,
                get_mr_evidence_references=store.get_mr_evidence_references,get_mr_evidence=store.get_mr_evidence)
            with patch.object(store,'_validate_result_directory',wraps=store._validate_result_directory) as checked:
                self.assertEqual(f.resolve_file('734'),rows)
                cold = sum('android-build' in call.args[0].parts for call in checked.call_args_list)
                self.assertGreater(cold,0)
                self.assertEqual(f.resolve_file('734'),rows)
                self.assertEqual(sum('android-build' in call.args[0].parts for call in checked.call_args_list),cold)
        graph.write_bytes(graph_bytes)
        marker = file_identity(target/'complete.json')
        path = raw/'line-evidence.json'
        saved = path.read_bytes()
        path.unlink()
        with self.assertRaises(CoverageReportError):store.get_report(cycle)
        self.assertEqual(file_identity(target/'complete.json'),marker)
        path.write_bytes(saved)
        recovered = f.resolve_file('732')
        self.assertEqual((recovered[2]['state'],recovered[3]['state']),('covered','uncovered'))
        self.assertEqual({key:recovered[2]['evidence'][key] for key in rows[2]['evidence']},rows[2]['evidence'])
        self.assertEqual(recovered[2]['coverage_source'],
            'current_build' if inputs['formal_format'] == FORMAT else rows[2]['coverage_source'])
