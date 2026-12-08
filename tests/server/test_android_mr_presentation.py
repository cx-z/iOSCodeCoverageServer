"""Android strict classification through the real fixed-Git projector and resolver."""

import copy
from types import SimpleNamespace
import unittest

from ioscoverage.projects import ProjectRegistry
from ioscoverage.server.mr_coverage_resolver import MergeRequestCoverageResolver
from tests.analysis import test_android_history as harness


class AndroidStrictPresentationTests(unittest.TestCase):
    def setUp(self):
        """Substitute only store/GitLab reads; project real fixed Java source and raw counters."""
        self.fixture = harness.AndroidHistoryTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.evidence,self.diff = self.fixture.java_evidence()
        self.f = self.fixture.f
        self.formal = self.f.projector.project(self.f.cycle,self.diff,[self.evidence],
            dict(build_id=self.evidence['build_id'],details={}))
        self.report = dict(coverage_engine='jacoco',generation=7,current_build_id=self.evidence['build_id'],
            updated_at='2026-01-01T00:00:00Z',orchestration_input_sha256='a'*64,
            cycle_input_set_sha256='b'*64,summary=copy.deepcopy(self.formal['summary']))
        registry = ProjectRegistry.from_document(dict(schema_version=2,projects=[dict(
            project='ExampleApp',display_name='Example App',repository_path=str(self.f.root),
            gitlab=dict(host='git.example.test',project_path='fixture/android'),
            platform='android',coverage_engine='jacoco',allowed_application_ids=['fixture'])]))
        self.url = 'https://git.example.test/fixture/android/merge_requests/18/diffs'
        gitlab = SimpleNamespace(project_registry=registry,fetch_version_refs=lambda url,version:self.diff)
        reports = SimpleNamespace(get_report=lambda cycle:copy.deepcopy(self.report),
            get_mr_evidence_references=lambda cycle,report:[],
            get_mr_evidence=lambda cycle,report,references,**kwargs:[copy.deepcopy(self.evidence)],
            get_mr_report_snapshot=lambda cycle,report,**kwargs:copy.deepcopy(self.formal))
        self.resolver = MergeRequestCoverageResolver(gitlab,
            SimpleNamespace(get_build=lambda key:copy.deepcopy(self.f.builds[key])),None,reports)
        self.resolver.resolve = lambda url,**kwargs:dict(cycle=dict(id=self.f.cycle),
            report=self.resolver._report_document(self.f.cycle,self.report,self.diff),
            analysis=dict(status='succeeded'),mr=dict(diff=self.diff))

    def test_equal_totals_but_swapped_line_states_are_not_strict(self):
        """Formal and MR may have identical totals while assigning green to different rows."""
        rows = next(d['lines'] for d in self.formal['details'].values()
                    if d['file']['repo_relative_path']=='Model.java')
        for row in rows:
            if row['new_line_number'] in (2,3):
                row.update(state='uncovered' if row['new_line_number']==2 else 'covered',
                           instruction_evidence=dict(covered=1,missed=1))
        before = copy.deepcopy(self.formal)
        cycle = self.resolver._resolve_presentation(self.url,'123')
        self.assertFalse(cycle['projection']['strict_match'])
        self.assertEqual(cycle['projection']['summary'],self.report['summary'])
        extension = self.resolver.resolve_presentation(self.url,'123')
        self.assertEqual(extension['presentation_id'],cycle['presentation_id'])
        self.assertEqual(extension['projection']['summary']['measurable'],0)
        self.assertIsNone(extension['projection']['summary']['changed_line_coverage_percent'])
        file = next(f for f in cycle['projection']['files'] if f['repo_relative_path']=='Model.java')
        detail = self.resolver.resolve_presentation(self.url,'123',cycle['presentation_id'],file['file_id'])
        self.assertEqual(detail['file']['measurable'],0)
        self.assertIsNone(detail['file']['changed_line_coverage_percent'])
        self.assertEqual({l['new_line_number']:l['state'] for l in detail['lines']}[3],'uncovered')
        cached = self.resolver._presentations[cycle['presentation_id']][1]
        self.assertEqual(cached['summary'],self.report['summary'])
        self.assertEqual(self.formal,before)

    def test_equal_refs_totals_and_line_states_remain_strict(self):
        """A matching complete classification retains the existing strict percentage contract."""
        result = self.resolver.resolve_presentation(self.url,'123')
        self.assertTrue(result['projection']['strict_match'])
        self.assertEqual(result['projection']['summary'],self.report['summary'])
        self.assertGreater(result['projection']['summary']['measurable'],0)

    def test_equal_states_at_different_coordinates_are_not_strict(self):
        """Matching category counts cannot substitute another new-side coordinate."""
        for detail in self.formal['details'].values():
            for row in detail['lines']:
                row['new_line_number'] += 100
        result = self.resolver.resolve_presentation(self.url,'123')
        self.assertFalse(result['projection']['strict_match'])

    def test_equal_totals_with_another_path_or_duplicate_coordinate_are_not_strict(self):
        """Compare complete row identities and reject duplicates instead of silently collapsing them."""
        original = copy.deepcopy(self.formal)
        for change in ('path','duplicate'):
            with self.subTest(change=change):
                self.formal = copy.deepcopy(original)
                detail = next(iter(self.formal['details'].values()))
                if change == 'path':
                    detail['file']['repo_relative_path'] = 'other/Model.java'
                else:
                    detail['lines'].append(copy.deepcopy(detail['lines'][0]))
                result = self.resolver.resolve_presentation(self.url,'124' if change == 'path' else '125')
                self.assertFalse(result['projection']['strict_match'])
