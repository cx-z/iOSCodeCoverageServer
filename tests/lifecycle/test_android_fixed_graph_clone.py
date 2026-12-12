"""Fixed graph clones keep exact per-object validation and independent lifetimes."""

import errno
import json
import os
import shutil
import stat
import sys
import unittest
from unittest.mock import patch

from ioscoverage.analysis.android import fixed_graph_clone as cloning
from ioscoverage.analysis.android.history import inherit
from ioscoverage.analysis.android.publication import file_identity
from ioscoverage.storage.android_evidence import load
from ioscoverage.storage.android_fixed_contract import FORMAT, object_directory
from ioscoverage.storage.android_formal_contract import FIXED_FORMAT
from ioscoverage.storage.android_independent_contract import FORMAT as RAW, INTERMEDIATE_STORAGE
from ioscoverage.storage.android_raw import load as load_raw
from ioscoverage.storage.reports import CoverageReportError, CoverageReportStore
from tests.lifecycle import test_android_formal_raw_reference as formal
from tests.lifecycle import test_android_independent_cleanup as independent


class AndroidFixedGraphCloneTests(unittest.TestCase):
    def setUp(self):
        self.fixture = independent.AndroidIndependentCleanupTests()
        self.fixture.fixed_storage = FORMAT
        self.fixture.independent_format = RAW
        self.fixture.intermediate_storage = INTERMEDIATE_STORAGE
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.publisher = formal.AndroidFormalRawReferenceTests()
        self.publisher.f = self.fixture
        self.publisher.formal_format = FIXED_FORMAT
        self.store = self.publisher.store = CoverageReportStore(self.fixture.paths.analysis_dir, None)
        self.inputs = json.loads((self.fixture.new / 'inputs.json').read_bytes())
        self.donor = object_directory(self.store, self.inputs)

    def variant(self, n):
        return dict(self.inputs, engine=dict(self.inputs['engine'], graph_clone_test=n))

    def read(self, directory):
        ref = next(ref for ref in self.fixture.refs() if ref['input_set_sha256'] == directory.name)
        return load(self.store, self.fixture.cycle, ref)

    def test_clone_owned_role_survives_donor_damage_and_offline_planning(self):
        """Consumers use the new object's inode even when the donor stops validating."""
        variant = self.variant(1)
        with patch.object(cloning.sys, 'platform', 'darwin'), patch.object(
                cloning, '_clone_file', wraps=cloning._clone_file) as clone:
            dependent = self.fixture.publish(variant)
        clone.assert_called_once()
        second = object_directory(self.store, variant)
        source, target = self.donor / cloning.GZIP_ROLE, second / cloning.GZIP_ROLE
        self.assertEqual(file_identity(source), file_identity(target))
        self.assertFalse(source.samefile(target))
        self.assertEqual(source.stat().st_nlink, 1)
        self.assertEqual(target.stat().st_nlink, 1)
        dependent_formal, _ = self.publisher.formal(dependent)
        old_formal, _ = self.publisher.formal(self.fixture.new)
        expected = self.store._load_state(self.fixture.cycle, self.publisher.state(dependent_formal))
        self.assertEqual(self.read(dependent)['payload'], self.read(self.fixture.new)['payload'])
        plan = self.fixture.cleaner.run()
        self.assertEqual(len(plan['fixed_dependencies']), 2)
        for damage in (b'corrupt', None):
            with self.subTest(damage=damage):
                if damage is None:
                    source.unlink()
                else:
                    source.write_bytes(damage)
                with self.assertRaises((ValueError, CoverageReportError)):
                    self.read(self.fixture.new)
                with self.assertRaises((ValueError, CoverageReportError)):
                    self.store._load_state(self.fixture.cycle, self.publisher.state(old_formal))
                self.assertEqual(self.store._load_state(self.fixture.cycle, self.publisher.state(dependent_formal)), expected)
                self.assertFalse(self.fixture.cleaner.run()['candidates'])

    def test_different_graph_and_unsupported_filesystem_keep_direct_storage(self):
        """Unequal bytes cannot reach the clone operation and unsupported clone falls back."""
        with patch.object(cloning.sys, 'platform', 'darwin'), patch.object(
                cloning, '_clone_file', return_value=False) as clone:
            fallback = self.fixture.publish(self.variant(2))
            clone.assert_called_once()
            clone.reset_mock()
            changed = self.fixture.publish(self.variant(3), {
                'engine/method-structure.tsv': 'M\tA\tZigpSQ==\t10\t\n',
            })
            clone.assert_not_called()
        for directory in (fallback, changed):
            self.read(directory)
        modified = object_directory(self.store, self.variant(3))
        self.assertNotEqual(file_identity(modified / cloning.GZIP_ROLE),
                            file_identity(self.donor / cloning.GZIP_ROLE))

    def test_history_consumes_graph_from_cloned_fixed_object(self):
        """Compiler-proven inheritance names the actual historical completion."""
        variant = self.variant(5)
        historical = self.fixture.publish(variant)
        directory = object_directory(self.store, variant)
        bundle = {name: (directory / name).read_bytes() for name in ('source-index.json', 'class-index.json')}
        for source in json.loads(bundle['source-index.json'])['files']:
            bundle[source['archive_path']] = (directory / 'source-snapshots' / source['sha256']).read_bytes()
        path = historical / 'line-evidence.json'
        row = next(row for row in load_raw(path, variant, expected=file_identity(path))['lines'] if row['line'] == 1)
        row.update(state='uncovered', covered=1, missed=1)
        row['contributors'][0].update(covered=1, missed=1)
        marker = file_identity(historical / 'complete.json')['sha256']
        inherited, = inherit(bundle, [row], self.donor / 'engine/method-structure.tsv',
            [dict(directory=historical, build_id=self.fixture.build, git_sha=self.inputs['git_sha'],
                  input_sha=historical.name, completion_sha=marker)],
            (directory / 'engine/class-metadata.tsv').read_text())
        self.assertEqual(inherited['state'], 'covered')
        self.assertEqual((inherited['covered'], inherited['missed']), (1, 1))
        proof, = inherited['historical_evidence']
        self.assertEqual(proof['completion_sha256'], marker)

    def test_wrong_clone_bytes_fall_back_and_keep_old_success(self):
        """A mismatched private clone is discarded and the fresh graph publishes."""
        old, _ = self.publisher.formal(self.fixture.new)
        state = self.publisher.state(old)
        expected = self.store._load_state(self.fixture.cycle, state)
        def wrong(source, target):
            shutil.copyfile(source, target)
            with target.open('ab') as output:
                output.write(b'wrong')
            return True
        variant = self.variant(4)
        with patch.object(cloning.sys, 'platform', 'darwin'), patch.object(cloning, '_clone_file', wrong):
            result = self.fixture.publish(variant)
        graph = object_directory(self.store, variant) / cloning.GZIP_ROLE
        self.assertEqual(file_identity(graph), file_identity(self.donor / cloning.GZIP_ROLE))
        self.read(result)
        self.assertEqual(self.store._load_state(self.fixture.cycle, state), expected)

    def test_missing_first_donor_does_not_hide_healthy_sibling(self):
        """A stale hint does not prevent looking for another candidate."""
        alternate = self.variant(6)
        self.fixture.publish(alternate)
        first, healthy = sorted((self.donor, object_directory(self.store, alternate)))
        (first / cloning.GZIP_ROLE).unlink()

        def copy_clone(source, target):
            """Report which donor provided the successfully published bytes."""
            shutil.copyfile(source, target)
            return True

        with patch.object(cloning.sys, 'platform', 'darwin'), patch.object(
                cloning, '_clone_file', side_effect=copy_clone) as clone:
            result = self.fixture.publish(self.variant(7))
        self.assertEqual(clone.call_args.args[0], healthy / cloning.GZIP_ROLE)
        self.read(result)

    def test_unsafe_or_corrupt_donors_fall_back_to_the_fresh_graph(self):
        """Neither matching metadata nor clone success makes damaged bytes eligible."""
        source = self.donor / cloning.GZIP_ROLE
        data = source.read_bytes()
        for kind in ('bad_crc', 'truncated', 'symlink', 'fifo'):
            with self.subTest(kind=kind):
                # Keep one donor in this isolated owner for each damaged case.
                private = self.fixture.paths.root / kind
                private.mkdir()
                owner = private/'owner'
                donor = owner/self.donor.name
                shutil.copytree(self.donor, donor)
                graph = private/cloning.GZIP_ROLE
                graph.parent.mkdir()
                graph.write_bytes(data)
                candidate = donor/cloning.GZIP_ROLE
                if kind == 'bad_crc':
                    candidate.write_bytes(data[:-8] + bytes([data[-8] ^ 1]) + data[-7:])
                elif kind == 'truncated':
                    candidate.write_bytes(data[:-1])
                else:
                    candidate.unlink()
                    if kind == 'fifo':
                        os.mkfifo(candidate)
                    else:
                        candidate.symlink_to(source)
                diagnostics = {}
                with patch.object(cloning.sys, 'platform', 'darwin'), patch.object(
                        cloning, '_clone_file', side_effect=lambda src, dst: bool(shutil.copyfile(src, dst))):
                    cloning.clone_matching_graph(self.store, owner, private, file_identity(graph), diagnostics)
                self.assertEqual(graph.read_bytes(), data)
                self.assertEqual(diagnostics, dict(outcome='candidate_fallback', rejected_candidates=1))

    @unittest.skipUnless(sys.platform == 'darwin', 'macOS native clone')
    def test_native_clone_keeps_fresh_permissions_across_donor_modes(self):
        """The destination publishes with the fresh file's mode on APFS."""
        donor = self.donor/cloning.GZIP_ROLE
        for fresh, source in ((0o600, 0o644), (0o644, 0o600)):
            with self.subTest(fresh=fresh, donor=source):
                staging = self.fixture.paths.root/f'clone-{fresh}'
                graph = staging/cloning.GZIP_ROLE
                graph.parent.mkdir(parents=True)
                shutil.copyfile(donor, graph)
                graph.chmod(fresh)
                donor.chmod(source)
                diagnostics = {}
                cloning.clone_matching_graph(self.store, self.donor.parent, staging, file_identity(graph), diagnostics)
                if diagnostics['outcome'] == 'unsupported':
                    self.skipTest('test volume does not support native clone')
                self.assertEqual(diagnostics, dict(outcome='hit', rejected_candidates=0))
                self.assertEqual(stat.S_IMODE(graph.stat().st_mode), fresh)
                self.assertFalse(graph.samefile(donor))

    def test_unexpected_clone_failure_preserves_fresh_bytes_and_reports_failure(self):
        """A system error keeps its strict failure path and bounded diagnostic."""
        staging = self.fixture.paths.root/'clone-error'
        graph = staging/cloning.GZIP_ROLE
        graph.parent.mkdir(parents=True)
        shutil.copyfile(self.donor/cloning.GZIP_ROLE, graph)
        expected = file_identity(graph)
        diagnostics = {}
        with patch.object(cloning.sys, 'platform', 'darwin'), patch.object(
                cloning, '_clone_file', side_effect=OSError(errno.ENOSPC, 'fixture')):
            with self.assertRaises(OSError):
                cloning.clone_matching_graph(self.store, self.donor.parent, staging, expected, diagnostics)
        self.assertEqual(file_identity(graph), expected)
        self.assertEqual(diagnostics, dict(outcome='failure', rejected_candidates=0))
