"""Real Android selection/loading inside the resolver's existing presentation cache."""

import copy
import json
import shutil
import threading
import unittest
import uuid
from concurrent.futures import Future, ThreadPoolExecutor
from types import SimpleNamespace
from unittest.mock import patch

from ioscoverage.analysis.android.publication import identity, write
from ioscoverage.analysis.mr_presentation import counts
from ioscoverage.lifecycle.cleanup import RuntimeCleanupError
from ioscoverage.projects import ProjectRegistry
from ioscoverage.server.mr_coverage_resolver import MergeRequestCoverageResolver
from ioscoverage.storage import android_selection
from ioscoverage.storage.reports import CoverageReportStore
from tests.analysis import test_android_history as git_harness
from tests.lifecycle import test_android_independent_cleanup as disk_harness


class AndroidSelectionCacheTests(unittest.TestCase):
    def setUp(self):
        """Combine completion-valid duplicates with real fixed Git and production projection."""
        self.disk = disk_harness.AndroidIndependentCleanupTests()
        self.disk.independent_format = getattr(self,'independent_format',None)
        self.disk.intermediate_storage = getattr(self,'intermediate_storage',None)
        self.disk.fixed_storage = getattr(self,'fixed_storage',None)
        self.disk.setUp()
        self.addCleanup(self.disk.doCleanups)
        self.git = git_harness.AndroidHistoryTests()
        self.git.setUp()
        self.addCleanup(self.git.doCleanups)
        source = 'class A { static int f() { return 0; } }\n// second\n// third\n'
        sha = self.git.f.commit({'A.java':source})
        self.diff = dict(base_sha=self.git.f.base,start_sha=self.git.f.base,head_sha=sha)
        build = self.disk.snapshot['builds'][0]
        manifest = json.loads(build['manifest_json'])
        manifest.update(git_sha=sha,merge_base_sha=self.diff['base_sha'],target_sha_at_build=self.diff['start_sha'],
                        process_scope='main',scope_policy='all')
        build.update(manifest_json=json.dumps(manifest),manifest_sha256=identity(manifest))
        manifest_path = self.disk.paths.data_dir/'cycles'/self.disk.cycle/'builds'/self.disk.build/'manifest.json'
        manifest_path.unlink()
        write(manifest_path,manifest)
        self.disk.inputs.update(git_sha=sha,merge_base_sha=self.diff['base_sha'],
            target_sha_at_build=self.diff['start_sha'],manifest_sha256=identity(manifest))
        shutil.rmtree(self.disk.old)
        shutil.rmtree(self.disk.new)
        for nonce in range(1000):
            self.disk.inputs['engine']['nonce'] = nonce
            old = dict(self.disk.inputs,runs=self.disk.run_inputs[:1])
            new = dict(self.disk.inputs,runs=self.disk.run_inputs)
            if identity(new)<identity(old):
                break
        self.padding = {'proof-padding.bin':'x'*getattr(self,'padding_bytes',256*1024)}
        self.disk.old = self.disk.publish(old,self.padding)
        self.disk.new = self.disk.publish(new,self.padding)
        self.store = CoverageReportStore(self.disk.paths.analysis_dir,None)
        self.report = dict(coverage_engine='jacoco',generation=7,current_build_id=self.disk.build,
            updated_at='fixture',orchestration_input_sha256='a'*64,cycle_input_set_sha256='b'*64,
            summary=counts([],coverage_available=True))
        public_build = dict(build,git_sha=sha,manifest=manifest)
        public_build.pop('manifest_json')
        registry = ProjectRegistry.from_document(dict(schema_version=2,projects=[dict(
            project='ExampleApp',display_name='Example App',repository_path=str(self.git.f.root),
            gitlab=dict(host='git.example.test',project_path='fixture/android'),platform='android',
            coverage_engine='jacoco',allowed_application_ids=['fixture'])]))
        self.url = 'https://git.example.test/fixture/android/merge_requests/18/diffs'
        self.store.get_report = lambda cycle:copy.deepcopy(self.report)
        self.store.get_mr_report_reference = self.store.get_report
        self.store.get_mr_report_snapshot = lambda *args,**kwargs:dict(files=[],details={},summary=counts([],coverage_available=True),
            source_bindings={'A.java':dict(source_root_id='main',module_id=':app')})
        self.resolver = MergeRequestCoverageResolver(
            SimpleNamespace(project_registry=registry,fetch_version_refs=lambda *args:dict(self.diff)),
            SimpleNamespace(get_build=lambda key:copy.deepcopy(public_build)),None,self.store)
        self.resolver.resolve = lambda *args,**kwargs:dict(cycle=dict(id=self.disk.cycle),
            report=self.resolver._report_document(self.disk.cycle,self.report,self.diff),
            analysis=dict(status='succeeded'),mr=dict(diff=self.diff))

    def resolve(self, version='123'):
        """Exercise the real discovery, cache, selection, loader and projector chain."""
        return self.resolver._resolve_presentation(self.url,version)

    def detail(self, result):
        """Read the issued immutable A.java detail without revisiting disk evidence."""
        file = next(f for f in result['projection']['files'] if f['repo_relative_path']=='A.java')
        return self.resolver._resolve_presentation(self.url,result['page_version'],
            result['presentation_id'],file['file_id'])

    def test_hot_refresh_skips_proof_and_preserves_complete_evidence_identity(self):
        """Discovery does no full validation and warm snapshots reuse their exact contents."""
        with patch.object(android_selection,'validate',wraps=android_selection.validate) as proof:
            discovered = self.store.get_mr_evidence_references(self.disk.cycle,self.report)
            self.assertEqual(len(discovered),2)
            self.assertEqual(proof.call_count,0)
            first = self.resolve()
            detail = self.detail(first)
            self.assertEqual(proof.call_count,2)
            self.assertEqual(self.resolve(),first)
            self.assertEqual(self.detail(first),detail)
            self.assertEqual(proof.call_count,2)
        green = next(l for l in detail['lines'] if l['new_line_number']==1)
        self.assertEqual(green['state'],'covered')
        self.assertEqual(green['evidence']['input_set_sha256'],self.disk.new.name)

    def test_concurrent_requests_share_one_in_flight_proof(self):
        """A waiter joins the existing Future before the owner may finish validation."""
        started, release, joined = threading.Event(), threading.Event(), threading.Event()
        validate, future_result = android_selection.validate, Future.result

        def slow_proof(*args,**kwargs):
            """Hold the single cold owner at its real proof boundary."""
            started.set()
            if not release.wait(5):
                raise RuntimeError('proof gate timed out')
            return validate(*args,**kwargs)

        def wait_on_future(future,*args,**kwargs):
            """Identify only the resolver's Future, not executor-result waits."""
            with self.resolver._presentation_lock:
                pending = future in self.resolver._projection_pending.values()
            if pending:
                joined.set()
            return future_result(future,*args,**kwargs)

        with patch.object(android_selection,'validate',side_effect=slow_proof) as proof, \
                patch.object(Future,'result',wait_on_future), ThreadPoolExecutor(max_workers=2) as pool:
            try:
                first = pool.submit(self.resolve)
                self.assertTrue(started.wait(5))
                second = pool.submit(self.resolve)
                self.assertTrue(joined.wait(5))
                self.assertEqual(proof.call_count,1)
            finally:
                release.set()
            self.assertEqual(first.result(5),second.result(5))
            self.assertEqual(proof.call_count,2)
        self.assertFalse(self.resolver._projection_pending)

    def test_failed_proof_retries_even_when_all_fallback_evidence_loads(self):
        """Transient selection failure cannot be hidden by a healthy fallback projection."""
        clock = [0]
        with patch('ioscoverage.server.mr_coverage_resolver.time.monotonic',side_effect=lambda:clock[0]):
            with patch.object(android_selection,'validate',side_effect=OSError('temporary proof failure')):
                degraded = self.resolve()
            old_detail = self.detail(degraded)
            self.assertTrue(self.resolver._presentations[degraded['presentation_id']][1]['retryable'])
            with patch.object(android_selection,'validate',wraps=android_selection.validate) as proof:
                self.assertEqual(self.resolve(),degraded)
                self.assertEqual(proof.call_count,0)
                clock[0] = 16
                recovered = self.resolve()
                self.assertEqual(proof.call_count,2)
        self.assertNotEqual(recovered['presentation_id'],degraded['presentation_id'])
        self.assertEqual(self.detail(recovered)['lines'],old_detail['lines'])
        self.assertEqual(self.detail(degraded),old_detail)

    def test_evidence_corruption_recovers_without_rebinding_issued_snapshots(self):
        """A cold failure retains the old raw hit; timed recovery restores the keeper source."""
        healthy = self.resolve()
        healthy_detail = self.detail(healthy)
        graph = self.disk.new/'engine/method-structure.tsv'
        raw = graph.read_bytes()
        for version,failure in (('124','corrupt'),('125','missing')):
            if failure == 'corrupt':
                graph.write_bytes(b'changed')
            else:
                graph.unlink()
            clock = [0]
            with patch('ioscoverage.server.mr_coverage_resolver.time.monotonic',side_effect=lambda:clock[0]):
                degraded = self.resolve(version)
                degraded_detail = self.detail(degraded)
                self.assertEqual(degraded_detail['lines'][0]['evidence']['input_set_sha256'],self.disk.old.name)
                graph.write_bytes(raw)
                self.assertEqual(self.resolve(version),degraded)
                clock[0] = 16
                recovered = self.resolve(version)
            self.assertEqual(self.detail(recovered)['lines'],healthy_detail['lines'])
            self.assertNotEqual(recovered['presentation_id'],degraded['presentation_id'])
            self.assertEqual(self.detail(degraded),degraded_detail)
        self.assertEqual(self.detail(healthy),healthy_detail)

    def test_declared_legacy_contract_does_not_expire_healthy_cache(self):
        """Missing sidecar in the declared format is incomparable, not a timed read failure."""
        marker = self.disk.old/'complete.json'
        completion = json.loads(marker.read_bytes())
        completion['outputs'].pop('source-classification.json')
        (self.disk.old/'source-classification.json').unlink()
        marker.write_text(json.dumps(completion))
        clock = [0]
        with patch('ioscoverage.server.mr_coverage_resolver.time.monotonic',side_effect=lambda:clock[0]), \
                patch.object(self.store,'get_mr_evidence',wraps=self.store.get_mr_evidence) as load:
            first = self.resolve()
            clock[0] = 16
            self.assertEqual(self.resolve(),first)
            self.assertEqual(load.call_count,1)
        self.assertFalse(self.resolver._presentations[first['presentation_id']][1]['retryable'])

    def test_completion_change_and_removal_invalidate_raw_discovery_key(self):
        """Even an omitted duplicate stays in cache identity; marker changes and removal invalidate."""
        first = self.resolve()
        old_detail = self.detail(first)
        marker = self.disk.old/'complete.json'
        marker.write_bytes(marker.read_bytes()+b'\n')
        second = self.resolve()
        self.assertNotEqual(first['presentation_id'],second['presentation_id'])
        marker.unlink()
        third = self.resolve()
        self.assertNotEqual(second['presentation_id'],third['presentation_id'])
        self.assertEqual(self.detail(third)['lines'],old_detail['lines'])
        self.assertEqual(self.detail(first),old_detail)

    def test_online_cache_cannot_authorize_offline_cleanup(self):
        """Warm presentation reuse never replaces the cleaner's full physical proof."""
        self.resolve()
        with patch.object(android_selection,'validate',wraps=android_selection.validate) as proof:
            plan = self.disk.cleaner.run()
            self.assertEqual(len(plan['candidates']),1)
            self.assertEqual(proof.call_count,2)
        graph = self.disk.new/'engine/method-structure.tsv'
        graph.write_bytes(b'keeper drift')
        self.assertFalse(self.disk.cleaner.run()['candidates'])
        with patch.object(android_selection,'validate',wraps=android_selection.validate) as proof:
            with self.assertRaises(RuntimeCleanupError):
                self.disk.cleaner.run(True,plan)
            self.assertGreaterEqual(proof.call_count,1)
        self.assertTrue(self.disk.old.exists())

    def test_new_run_completion_invalidates_without_new_formal_generation(self):
        """A newly published actual Run set enters discovery even if raw counters coincide."""
        first = self.resolve()
        old_detail = self.detail(first)
        extra = dict(self.disk.run_inputs[0],id=str(uuid.uuid4()))
        self.disk.publish(dict(self.disk.inputs,runs=self.disk.run_inputs+[extra]),self.padding)
        with patch.object(android_selection,'validate',wraps=android_selection.validate) as proof:
            second = self.resolve()
            self.assertGreaterEqual(proof.call_count,2)
        self.assertNotEqual(first['presentation_id'],second['presentation_id'])
        self.assertEqual(first['report']['generation'],second['report']['generation'])
        self.assertEqual(self.detail(first),old_detail)

    def test_eviction_discards_online_proof_with_its_presentation(self):
        """Selection has the same eight-entry lifetime as the existing bounded cache."""
        first = self.resolve()
        for version in range(124,132):
            self.resolve(str(version))
        self.assertEqual(len(self.resolver._presentations),8)
        self.assertNotIn(first['presentation_id'],self.resolver._presentations)
        with patch.object(android_selection,'validate',wraps=android_selection.validate) as proof:
            rebuilt = self.resolve()
            self.assertEqual(proof.call_count,2)
        self.assertEqual(first,rebuilt)
