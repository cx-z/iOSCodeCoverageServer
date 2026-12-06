"""Both delta generations must reprove history before cycle-only recovery."""

import json
import shutil
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from ioscoverage.analysis.android.analyzer import AndroidCycleAnalyzer
from ioscoverage.analysis.android.publication import file_identity
from ioscoverage.analysis.command_runner import EvidenceCommandRunner
from ioscoverage.storage.android_formal_contract import validate_history
from ioscoverage.storage.android_formal_evidence import FORMATS
from ioscoverage.storage.reports import CoverageReportError
from tests.lifecycle import test_android_formal_raw_reference as formal


class AndroidFormalHistoryRecoveryTests(unittest.TestCase):
    def test_both_versions_reject_missing_drifted_or_foreign_history_on_recovery(self):
        """Exercise real _finish gates, including when no row inherited a hit."""
        for version in FORMATS:
            for damage in ('missing','completion','owner','output','fixed'):
                with self.subTest(version=version,damage=damage):
                    self._check_recovery(version,damage)

    def _check_recovery(self, version, damage):
        """Restore only private fixture damage; failed recovery must publish nothing."""
        publisher = formal.AndroidFormalRawReferenceTests()
        publisher.formal_format = version
        publisher.setUp()
        try:
            old,_ = publisher.formal(publisher.f.old)
            old_marker = file_identity(old/'complete.json')
            history = dict(build_id=publisher.f.build,
                git_sha=json.loads((publisher.f.old/'inputs.json').read_bytes())['git_sha'],
                input_sha=publisher.f.old.name,
                completion_sha=file_identity(publisher.f.old/'complete.json')['sha256'])
            if damage=='owner':history['git_sha']='f'*40
            current,inputs = publisher.formal(publisher.f.new,[history])
            if damage!='owner':validate_history(publisher.store,inputs)
            orchestration = publisher.f.paths.analysis_dir/'cycle-latest'/publisher.f.cycle/current.name
            shutil.rmtree(orchestration)
            stage = publisher.f.paths.analysis_dir/'recovery-stage'
            stage.mkdir()
            analyzer = AndroidCycleAnalyzer(SimpleNamespace(analysis_root=publisher.f.paths.analysis_dir/'single-build'))
            summary = json.loads((current/'summary.json').read_bytes())
            original = None
            isolated = publisher.f.old.with_name('isolated-history')
            if damage=='missing':publisher.f.old.rename(isolated)
            elif damage in ('completion','output','fixed'):
                name={'completion':'complete.json','output':'line-evidence.json',
                    'fixed':'engine/method-structure.tsv'}[damage]
                path = publisher.f.old/name
                original = path.read_bytes()
                path.write_bytes(original+b' ')
            try:
                with patch.object(EvidenceCommandRunner,'run',side_effect=AssertionError('recovery attempted Java')):
                    with self.assertRaises((ValueError,CoverageReportError)):
                        analyzer._finish(stage,current,orchestration,summary,current.name)
                with self.assertRaises((ValueError,CoverageReportError)):
                    validate_history(publisher.store,inputs)
                self.assertFalse(orchestration.exists())
                self.assertEqual(file_identity(old/'complete.json'),old_marker)
            finally:
                if damage=='missing':isolated.rename(publisher.f.old)
                elif original is not None:path.write_bytes(original)
            if damage=='owner':return
            with patch.object(EvidenceCommandRunner,'run',side_effect=AssertionError('restored recovery attempted Java')):
                result = analyzer._finish(stage,current,orchestration,summary,current.name)
            self.assertTrue((result.output_directory/'complete.json').is_file())
            self.assertEqual(file_identity(old/'complete.json'),old_marker)
            publisher.store._load_state(publisher.f.cycle,publisher.state(old))
        finally:
            publisher.doCleanups()
