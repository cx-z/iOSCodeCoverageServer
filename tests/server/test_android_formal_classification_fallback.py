"""Formal-bound compiler classifications survive unavailable MR candidates."""

import copy
import hashlib
import unittest

from ioscoverage.analysis.android.source_classification import POLICY
from ioscoverage.storage.reports import CoverageReportError
from tests.server import test_android_formal_fallback as formal


class AndroidFormalClassificationFallbackTests(unittest.TestCase):
    def setUp(self):
        """Use completed disk outputs, the real resolver and extension validator."""
        self.f = formal.AndroidFormalFallbackTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        source = self.f.h.f.projector.repository.source(self.f.h.diff['head_sha'],'Model.java')
        self.f.index['files'][0]['sha256'] = hashlib.sha256(source.encode()).hexdigest()
        self.classification = dict(schema_version=1,policy=POLICY,files=[dict(
            source_root_id='main',path='Model.java',module_id=':app',
            source_sha256=self.f.index['files'][0]['sha256'],
            lines={'1':'compiler_proven_declaration','3':'jacoco_zero_instruction_counter'})])
        self.publish()

    def publish(self):
        """Publish only this private fixture's new immutable inventory for each case."""
        for name,document in [('source-index.json',self.f.index),
                              ('source-classification.json',self.classification)]:
            self.f.disk._write_json(self.f.directory/name,document)
        self.f.disk.refresh_cycle_reference()
        self.f.h.report = self.f.disk.store.get_report(self.f.disk.cycle_id)

    def test_compiler_gray_survives_unavailable_candidates_and_partial_stays_red(self):
        """Only completion-bound zero-instruction classifications restore gray."""
        before = copy.deepcopy(self.f.h.report)
        for version,entries in [('801',[]),('802',[dict(build_id=self.f.current['build_id'],payload=None)])]:
            self.f.entries = entries
            rows = self.f.resolve_file(version)
            self.assertEqual(rows[1]['state'],'not_measurable')
            self.assertEqual(rows[1]['reason'],'compiler_proven_declaration')
            self.assertEqual(rows[2]['state'],'covered')
            self.assertEqual(rows[3]['state'],'uncovered')
        self.assertEqual(self.f.disk.store.get_report(self.f.disk.cycle_id),before)

    def test_sidecar_corruption_or_wrong_source_owner_rejects(self):
        """Physical corruption and semantically rebound classifications cannot authorize gray."""
        path = self.f.directory/'source-classification.json'
        path.write_bytes(b'{}')
        with self.assertRaises(CoverageReportError):
            self.f.disk.store.get_mr_report_snapshot(self.f.disk.cycle_id,self.f.h.report)
        for field,value in [('module_id',':other'),('source_sha256','b'*64)]:
            original = self.classification['files'][0][field]
            self.classification['files'][0][field] = value
            with self.assertRaises(CoverageReportError):self.publish()
            self.classification['files'][0][field] = original
        self.publish()

    def test_legacy_policy_does_not_restore_disallowed_classifications(self):
        """Version-one exclusions remain ignored by the established v2 validator."""
        self.classification['policy'] = 'android-source-classification/1'
        self.publish()
        self.assertEqual(self.f.resolve_file('803')[1]['state'],'uncovered')

    def test_another_head_cannot_reuse_even_unchanged_compiler_gray(self):
        """Classification requires a current Build, not merely mapped identical text."""
        h = self.f.h
        snapshot = self.f.disk.store.get_mr_report_snapshot(self.f.disk.cycle_id,h.report)
        head = h.f.commit({'Other.java':'class Other {}\n'})
        result = h.f.projector.project(self.f.disk.cycle_id,dict(h.diff,head_sha=head),[],
            dict(build_id=self.f.current['build_id'],**snapshot))
        rows = next(d['lines'] for d in result['details'].values() if d['file']['repo_relative_path']=='Model.java')
        self.assertEqual(next(r['state'] for r in rows if r['new_line_number']==1),'uncovered')
