"""Pre-helper graph reuse keeps complete fixed/output and offline proof duties."""

import copy
import json
import shutil
from unittest.mock import patch

from ioscoverage.analysis.android import fixed_storage
from ioscoverage.analysis.android.publication import file_identity
from ioscoverage.storage.android_fixed_contract import GRAPH_OUTPUTS,object_directory
from ioscoverage.storage.reports import CoverageReportError
from tests.lifecycle import test_android_shared_fixed as shared
from tests.lifecycle import test_android_independent_cleanup as independent


class AndroidGraphReuseTests(shared.AndroidSharedFixedTests):
    """Run existing full dependency/selection/fault checks with graph omission."""

    def setUp(self):
        """Use the new producer boundary for the second actual Run-set fixture."""
        publish = independent.AndroidIndependentCleanupTests.publish
        def reused(fixture,*args,**kwargs):
            fixture.reuse_graph = True
            return publish(fixture,*args,**kwargs)
        with patch.object(independent.AndroidIndependentCleanupTests,'publish',reused):
            super().setUp()
        self.f.reuse_graph = True

    def stage(self):
        """Create only other fixed roles, as the helper skip mode does."""
        directory = self.f.paths.analysis_dir/'graph-reuse-stage'
        directory.mkdir()
        for name in self.fixed['outputs'].keys()-GRAPH_OUTPUTS:
            target = directory/name
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(self.fixed['directory']/name,target)
        return directory

    def test_only_exact_absence_is_a_miss(self):
        """Tool/manifest/selection-policy changes miss; partial existing object fails."""
        self.assertEqual(fixed_storage.lookup(self.store,self.inputs),self.fixed)
        for field in ('manifest_sha256','engine','history_policy'):
            changed = copy.deepcopy(self.inputs)
            changed[field] = dict(selection=['other']) if field=='engine' else 'other'
            self.assertIsNone(fixed_storage.lookup(self.store,changed))
            directory = object_directory(self.store,changed)
            directory.mkdir(parents=True)
            with self.assertRaises(ValueError):fixed_storage.lookup(self.store,changed)

    def test_full_lookup_checks_all_roles_and_completion(self):
        """Validation failures never become misses or silent repairs."""
        for name in list(self.fixed['outputs'])+['complete.json','inputs.json']:
            path = self.fixed['directory']/name
            saved = path.read_bytes()
            path.write_bytes(saved+b'drift')
            try:
                with self.assertRaises((ValueError,CoverageReportError)):
                    fixed_storage.lookup(self.store,self.inputs)
            finally:path.write_bytes(saved)

    def test_external_graph_omits_only_two_roles_and_resyncs(self):
        """Other generated roles still compare exactly before durable reference use."""
        staged = self.stage()
        sync = fixed_storage.sync_result
        with patch.object(fixed_storage,'sync_result',wraps=sync) as observed:
            dependency = fixed_storage.lookup(self.store,self.inputs)
            actual = fixed_storage.externalize(self.store,staged,self.inputs,external_graph=dependency)
            self.assertEqual(actual,self.fixed)
            self.assertEqual(observed.call_count,2)
        self.assertEqual([p.name for p in staged.rglob('*') if p.is_file()],['fixed-reference.json'])

    def test_unbound_omission_missing_other_role_and_graph_mirrors_reject(self):
        """No missing-output exception is inferred from directory existence."""
        staged = self.stage()
        with self.assertRaises(ValueError):fixed_storage.externalize(self.store,staged,self.inputs)
        (staged/'fixed-reference.json').unlink()
        metadata = staged/'engine/class-metadata.tsv'
        saved = metadata.read_bytes();metadata.unlink()
        with self.assertRaises(ValueError):fixed_storage.externalize(self.store,staged,self.inputs,external_graph=self.fixed)
        metadata.write_bytes(saved)
        (staged/'engine/method-structure.tsv.gz').write_bytes(b'unexpected mirror')
        with self.assertRaises(ValueError):fixed_storage.externalize(self.store,staged,self.inputs,external_graph=self.fixed)

    def test_completion_and_role_drift_after_lookup_reject(self):
        """A fully valid replacement completion still cannot replace the pinned one."""
        staged = self.stage()
        dependency = fixed_storage.lookup(self.store,self.inputs)
        marker = self.fixed['directory']/'complete.json'
        marker.write_bytes(marker.read_bytes()+b'\n')
        with self.assertRaises(ValueError):fixed_storage.externalize(self.store,staged,self.inputs,external_graph=dependency)

    def test_lookup_fsync_failure_is_not_a_miss(self):
        """A completed object must re-establish durability before skip is authorized."""
        with patch.object(fixed_storage,'sync_result',side_effect=OSError('injected fsync')):
            with self.assertRaises(OSError):fixed_storage.lookup(self.store,self.inputs)
