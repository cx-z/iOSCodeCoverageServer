"""A completed rename alone cannot make a failed durability attempt successful."""

import json
import shutil
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from ioscoverage.analysis.android import publication
from ioscoverage.analysis.android.analyzer import AndroidCycleAnalyzer
from ioscoverage.analysis.command_runner import EvidenceCommandRunner
from ioscoverage.analysis.orchestrator import CycleAnalysisOrchestrationError
from ioscoverage.storage import android_raw
from ioscoverage.storage.android_fixed_contract import FORMAT as FIXED
from ioscoverage.storage.android_independent_contract import FORMAT,INTERMEDIATE_STORAGE
from ioscoverage.analysis.android.structure_storage import FORMAT as GRAPH
from ioscoverage.storage.android_formal_contract import DELTA_FORMAT
from ioscoverage.storage.reports import CoverageReportStore
from tests.lifecycle import test_android_independent_cleanup as independent
from tests.lifecycle import test_android_formal_raw_reference as formal


class AndroidOrchestrationReplayTests(unittest.TestCase):
    """Use real formal/raw/fixed completions and both analyzer publication branches."""

    def test_post_rename_error_replay_resyncs_cycle_and_orchestration_before_success(self):
        """Retry failed syncs, retain genuine old success and reuse immutable result bytes."""
        for failed_parent in ('cycle','orchestration'):
            with self.subTest(failed_parent=failed_parent):
                f=independent.AndroidIndependentCleanupTests()
                f.independent_format=FORMAT;f.raw_storage=android_raw.OCCURRENCE_FORMAT
                f.fixed_storage=FIXED;f.intermediate_storage=INTERMEDIATE_STORAGE
                f.setUp();self.addCleanup(f.doCleanups)
                publisher=formal.AndroidFormalRawReferenceTests()
                publisher.f=f;publisher.store=CoverageReportStore(f.paths.analysis_dir,None)
                publisher.formal_format=DELTA_FORMAT
                previous,_=publisher.formal(f.old)
                state=publisher.state(previous)
                old_report=publisher.store._load_state(f.cycle,state)
                old_files={p:publication.file_identity(p) for p in f.paths.analysis_dir.rglob('*') if p.is_file()}
                # Only bundle/tool execution is substituted; original inputs,
                # completion resolution, formal proofs, _finish and replay are real.
                build=dict(f.snapshot['builds'][0],git_sha=f.inputs['git_sha'],created_at='1')
                manifest=json.loads(build['manifest_json'])
                build_dir=f.paths.data_dir/'cycles'/f.cycle/'builds'/f.build
                artifact=build_dir/'artifacts'/'bundle.zip';artifact.parent.mkdir();artifact.write_bytes(b'fixture bundle')
                manifest['artifacts']={'analysis_bundle':dict(filename=artifact.name,**publication.file_identity(artifact))}
                (build_dir/'manifest.json').write_bytes(publication.encoded(manifest)+b'\n')
                build.update(manifest_json=json.dumps(manifest),manifest_sha256=publication.identity(manifest))
                raw_inputs=dict(f.inputs,manifest_sha256=build['manifest_sha256'],structure_storage=GRAPH,
                    runs=sorted(f.run_inputs,key=lambda r:r['id']))
                raw=f.publish(raw_inputs)
                current,_=publisher.formal(raw)
                orchestration=f.paths.analysis_dir/'cycle-latest'/f.cycle/current.name
                shutil.rmtree(orchestration)
                stage=f.paths.analysis_dir/'recovery-stage';stage.mkdir()
                config=SimpleNamespace(analysis_root=f.paths.analysis_dir/'single-build',database_path=f.paths.database,
                    data_dir=f.paths.data_dir,project_repository=lambda _:None)
                analyzer=AndroidCycleAnalyzer(config)
                summary=json.loads((current/'summary.json').read_bytes())
                real_sync=publication.sync
                def interrupted(path):
                    if path==orchestration.parent:raise OSError('injected post-rename ancestry sync')
                    return real_sync(path)
                with patch.object(publication,'sync',side_effect=interrupted):
                    with self.assertRaisesRegex(OSError,'post-rename'):
                        analyzer._finish(stage,current,orchestration,summary,current.name)
                self.assertTrue((orchestration/'complete.json').is_file())
                frozen={p:publication.file_identity(p) for p in (raw,current,orchestration) for p in p.rglob('*') if p.is_file()}
                snapshot=dict(cycle=dict(id=f.cycle,head_sha=build['git_sha'],project='fixture'),
                    builds=[build],runs=[dict(r,metadata_json=(f.paths.data_dir/'cycles'/f.cycle/'runs'/r['id']/'metadata.json').read_text()) for r in f.snapshot['runs']])
                boundary=current.parent if failed_parent=='cycle' else orchestration.parent
                def retry_failure(path):
                    if path==boundary:raise OSError('injected replay ancestry sync')
                    return real_sync(path)
                with patch('ioscoverage.analysis.android.analyzer.toolchain.load',return_value=(Path('/fixture/java'),Path('/fixture/helper'),raw_inputs['engine'])), \
                     patch('ioscoverage.analysis.android.analyzer.validate_bundle'), \
                     patch('ioscoverage.analysis.android.analyzer.read_archive',return_value={}), \
                     patch.object(EvidenceCommandRunner,'run',side_effect=AssertionError('replay launched helper')):
                    with patch.object(publication,'sync',side_effect=retry_failure):
                        with self.assertRaises(CycleAnalysisOrchestrationError) as rejected:
                            analyzer._analyze(snapshot)
                    self.assertIsInstance(rejected.exception.__cause__,OSError)
                    self.assertEqual(publisher.store._load_state(f.cycle,state),old_report)
                    synced=[]
                    def recorded(path):
                        synced.append(path);return real_sync(path)
                    with patch.object(publication,'sync',side_effect=recorded):
                        result=analyzer._analyze(snapshot)
                    self.assertTrue(result.idempotent_replay)
                    self.assertEqual(result.output_directory,orchestration)
                    for directory in (current,orchestration):
                        self.assertIn(directory/'complete.json',synced)
                        parent=directory
                        while True:
                            self.assertIn(parent,synced)
                            if parent.parent==parent:break
                            parent=parent.parent
                    self.assertLess(synced.index(current),synced.index(orchestration))
                for path,descriptor in {**old_files,**frozen}.items():
                    self.assertEqual(publication.file_identity(path),descriptor)
                self.assertEqual(publisher.store._load_state(f.cycle,state),old_report)
