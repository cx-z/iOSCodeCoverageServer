"""Raw-only independent contracts share full selection and deletion safety gates."""

import json

from ioscoverage.storage.android_evidence import load
from ioscoverage.storage.android_independent_contract import FORMAT
from ioscoverage.storage.android_selection import metadata,selection,replacement_reason
from ioscoverage.storage.reports import CoverageReportStore
from tests.lifecycle import test_android_independent_cleanup as full


class AndroidRawIndependentTests(full.AndroidIndependentCleanupTests):
    """Run every existing nonempty selection, dependency and quarantine case as raw."""

    independent_format = FORMAT

    def test_raw_contract_is_comparable_without_any_presentation_output(self):
        """A real nonempty proof consumes raw summaries and keeps full evidence SHA."""
        refs = self.refs()
        proof = selection(self.paths.analysis_dir,self.cycle,refs)
        self.assertEqual(len(proof['duplicates']),1)
        self.assertFalse(proof['retryable'])
        self.assertNotIn('contract_not_comparable',proof['reasons'].values())
        for ref in refs:
            item = metadata(self.paths.analysis_dir,self.cycle,ref)
            names = item['completion']['outputs']
            self.assertFalse(any(n.startswith('build-source-files/') for n in names))
            self.assertNotIn('formal-line-evidence.json',names)
            self.assertNotIn('cumulative-line-coverage.json',names)
            self.assertEqual(load(CoverageReportStore(self.paths.analysis_dir,None),self.cycle,ref)
                ['export_sha256'],names['line-evidence.json']['sha256'])
        self.assertEqual(len(self.cleaner.run()['candidates']),1)

    def test_different_output_contracts_do_not_substitute(self):
        """Even equal raw facts and Runs cannot erase legacy full provenance."""
        inputs = json.loads((self.old/'inputs.json').read_bytes())
        inputs.pop('independent_format')
        legacy = self.publish(inputs)
        refs = self.refs()
        full = next(metadata(self.paths.analysis_dir,self.cycle,r) for r in refs
                    if r['input_set_sha256']==legacy.name)
        raw = next(metadata(self.paths.analysis_dir,self.cycle,r) for r in refs
                   if r['input_set_sha256']==self.new.name)
        self.assertEqual(replacement_reason(full,raw),'identity_or_policy_differs')
        self.assertEqual(replacement_reason(raw,full),'identity_or_policy_differs')
        self.assertIn(legacy.name,[r['input_set_sha256'] for r in selection(
            self.paths.analysis_dir,self.cycle,refs)['references']])

    def test_missing_declared_raw_duty_is_retryable_and_cannot_be_loaded(self):
        """A broken new contract cannot masquerade as an incomparable legacy result."""
        marker = self.new/'complete.json'
        complete = json.loads(marker.read_bytes())
        complete['outputs'].pop('source-classification.json')
        (self.new/'source-classification.json').unlink()
        marker.write_text(json.dumps(complete))
        refs = self.refs()
        proof = selection(self.paths.analysis_dir,self.cycle,refs)
        self.assertTrue(proof['retryable'])
        self.assertFalse(proof['duplicates'])
        with self.assertRaises(ValueError):
            load(CoverageReportStore(self.paths.analysis_dir,None),self.cycle,refs[0])
        self.assertFalse(self.cleaner.run()['candidates'])

    def test_source_snapshots_cannot_be_omitted_from_completion(self):
        """A syntactically valid marker cannot drop history's frozen source duty."""
        marker = self.new/'complete.json'
        complete = json.loads(marker.read_bytes())
        name = next(n for n in complete['outputs'] if n.startswith('source-snapshots/'))
        complete['outputs'].pop(name)
        (self.new/name).unlink()
        marker.write_text(json.dumps(complete))
        refs = self.refs()
        with self.assertRaises(ValueError):
            load(CoverageReportStore(self.paths.analysis_dir,None),self.cycle,refs[0])
        proof = selection(self.paths.analysis_dir,self.cycle,refs)
        self.assertTrue(proof['retryable'])
        self.assertFalse(proof['duplicates'])
        self.assertFalse(self.cleaner.run()['candidates'])

    def test_unknown_format_never_authorizes_consumption_or_substitution(self):
        """Future contracts fail closed rather than being interpreted as raw/1."""
        inputs = json.loads((self.new/'inputs.json').read_bytes())
        inputs['independent_format'] = 'android-independent-raw/unknown'
        unknown = self.publish(inputs)
        refs = self.refs()
        ref = next(r for r in refs if r['input_set_sha256']==unknown.name)
        with self.assertRaises(ValueError):
            load(CoverageReportStore(self.paths.analysis_dir,None),self.cycle,ref)
        self.assertIn(ref,selection(self.paths.analysis_dir,self.cycle,refs)['references'])
