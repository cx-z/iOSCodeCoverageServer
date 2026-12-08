"""Compare bounded and full raw projection over the existing fixed-Git cases."""

from unittest.mock import patch

from tests.analysis import test_android_history as history


class AndroidRawCoordinatesTests(history.AndroidHistoryTests):
    """Exercise rename, ambiguity, refs, partial hits and exact source ownership."""

    def setUp(self):
        """Compare every harness projection, including all provenance members."""
        super().setUp()
        presenter = self.f.projector
        project = presenter.project

        def compared(cycle_id, diff, evidence, published=None):
            """Reduce only line indexes; retain bindings, contributors and order."""
            scope = presenter.android_raw_coordinates(cycle_id, diff,
                dict.fromkeys(item['build_id'] for item in evidence))
            bounded = []
            for item in evidence:
                payload = item.get('payload')
                if payload and item['build_id'] in scope:
                    payload = dict(payload, lines={key:row for key,row in payload['lines'].items()
                                                  if key in scope[item['build_id']]})
                bounded.append(dict(item, payload=payload))
            expected = project(cycle_id, diff, evidence, published)
            actual = project(cycle_id, diff, bounded, published)
            self.assertEqual(actual, expected)
            return actual

        presenter.project = compared

    def test_mapping_failure_retains_full_build_and_does_not_seed_later_scope(self):
        """A transient source failure cannot authorize dropping any raw row."""
        f = self.f
        diff = dict(base_sha=f.base, start_sha=f.base, head_sha=f.a)
        with patch.object(f.projector, '_file_evidence', return_value=None):
            self.assertEqual(f.projector.android_raw_coordinates(f.cycle, diff, [self.old['build_id']]), {})
        scope = f.projector.android_raw_coordinates(f.cycle, diff, [self.old['build_id']])
        self.assertEqual(scope[self.old['build_id']], frozenset(self.old['payload']['lines']))

    def test_bad_current_diff_and_wrong_owner_leave_scope_unbounded(self):
        """Optional residency preparation never replaces the projector's error path."""
        f = self.f
        diff = dict(base_sha=f.base, start_sha=f.base, head_sha=f.a)
        with patch.object(f.projector, '_diff', side_effect=ValueError('unavailable')):
            self.assertEqual(f.projector.android_raw_coordinates(f.cycle, diff, [self.old['build_id']]), {})
        self.assertEqual(f.projector.android_raw_coordinates('wrong-cycle', diff, [self.old['build_id']]), {})

    def test_zero_candidates_add_no_git_reads(self):
        """Formal-only fallback needs no independent coordinate plan."""
        with patch.object(self.f.projector,'_diff',side_effect=AssertionError('unexpected Git read')):
            self.assertEqual(self.f.projector.android_raw_coordinates(self.f.cycle, {}, []), {})
