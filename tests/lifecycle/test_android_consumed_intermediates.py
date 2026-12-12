"""Consumed-intermediate policy retains strict selection and dependency proofs."""

import json

from ioscoverage.storage.android_evidence import load
from ioscoverage.storage.android_independent_contract import (INTERMEDIATE_STORAGE,TRIMMED_INTERMEDIATE_STORAGE,
    MERGED_EXEC,validate_outputs)
from ioscoverage.storage.android_selection import metadata,replacement_reason,selection
from ioscoverage.storage.reports import CoverageReportStore,CoverageReportError
from tests.lifecycle import test_android_raw_independent as raw
from tests.lifecycle import test_android_formal_raw_reference as formal


class AndroidConsumedIndependentTests(raw.AndroidRawIndependentTests):
    """Repeat nonempty offline apply, dependency, keeper and future-head cases."""

    intermediate_storage = INTERMEDIATE_STORAGE

    def test_mixed_policies_do_not_substitute_and_old_declared_files_stay_required(self):
        """A new policy cannot excuse a missing output in an old completion."""
        inputs = json.loads((self.old/'inputs.json').read_bytes())
        inputs.pop('intermediate_storage')
        legacy = self.publish(inputs)
        refs = self.refs()
        items = {r['input_set_sha256']:metadata(self.paths.analysis_dir,self.cycle,r) for r in refs}
        self.assertEqual(replacement_reason(items[legacy.name],items[self.new.name]),'identity_or_policy_differs')
        store = CoverageReportStore(self.paths.analysis_dir,None)
        ref = next(r for r in refs if r['input_set_sha256']==legacy.name)
        load(store,self.cycle,ref)
        for name in ('engine/method-lines.tsv','engine/jacoco.xml'):
            path = legacy/name
            saved = path.read_bytes()
            path.unlink()
            with self.assertRaises(CoverageReportError):load(store,self.cycle,ref)
            self.assertIn(ref,selection(self.paths.analysis_dir,self.cycle,refs)['references'])
            candidates = self.cleaner.run()['candidates']
            self.assertFalse(any(legacy.name in (x['reference']['input_set_sha256'],
                x['replacement']['input_set_sha256']) for x in candidates))
            path.write_bytes(saved)

    def test_policy_rejects_unknown_missing_retained_exec_and_intermediate_mirrors(self):
        """New policy is an exact duty, not a generic missing-file exception."""
        inputs = json.loads((self.new/'inputs.json').read_bytes())
        outputs = json.loads((self.new/'complete.json').read_bytes())['outputs']
        validate_outputs(inputs,outputs)
        with self.assertRaises(ValueError):validate_outputs(dict(inputs,intermediate_storage='unknown'),outputs)
        with self.assertRaises(ValueError):validate_outputs(inputs,{k:v for k,v in outputs.items() if k!='engine/merged.exec'})
        for name in ('engine/method-lines.tsv','engine/jacoco.xml'):
            with self.assertRaises(ValueError):validate_outputs(inputs,dict(outputs,**{name:dict(size=0,sha256='0'*64)}))
        trimmed = dict(inputs,intermediate_storage=TRIMMED_INTERMEDIATE_STORAGE)
        with self.assertRaises(ValueError):validate_outputs(trimmed,outputs)
        validate_outputs(trimmed,{k:v for k,v in outputs.items() if k!=MERGED_EXEC})

    def test_v2_reads_without_exec_and_keeps_v1_incomparable(self):
        """New retention cannot excuse a missing v1 merged file."""
        inputs = json.loads((self.new/'inputs.json').read_bytes())
        trimmed = self.publish(dict(inputs,intermediate_storage=TRIMMED_INTERMEDIATE_STORAGE))
        refs = {r['input_set_sha256']:r for r in self.refs()}
        store = CoverageReportStore(self.paths.analysis_dir,None)
        items = {d.name:metadata(self.paths.analysis_dir,self.cycle,refs[d.name])
                 for d in (self.new,trimmed)}
        self.assertEqual(replacement_reason(items[self.new.name],items[trimmed.name]),'identity_or_policy_differs')
        (self.new/MERGED_EXEC).unlink()
        with self.assertRaises(CoverageReportError):load(store,self.cycle,refs[self.new.name])
        load(store,self.cycle,refs[trimmed.name])


class AndroidConsumedFormalTests(formal.AndroidFormalRawReferenceTests):
    """Repeat exact references, mixed history, recovery and quarantine protection."""

    intermediate_storage = TRIMMED_INTERMEDIATE_STORAGE

    def test_old_full_raw_and_new_trimmed_history_close_without_cross_policy_replacement(self):
        """Mix actual policy absence/presence and both graph representations."""
        from ioscoverage.analysis.android.publication import file_identity
        from ioscoverage.analysis.android.structure_storage import FORMAT as GRAPH_FORMAT
        old_inputs = json.loads((self.f.old/'inputs.json').read_bytes())
        old_inputs.pop('intermediate_storage')
        full_inputs = dict(old_inputs)
        full_inputs.pop('independent_format')
        old_full = self.f.publish(full_inputs)
        old_raw = self.f.publish(dict(old_inputs,structure_storage=GRAPH_FORMAT))
        v1_raw = self.f.publish(dict(old_inputs,intermediate_storage=INTERMEDIATE_STORAGE))
        previous,_ = self.formal(old_raw)
        history = [dict(build_id=self.f.build,git_sha=old_inputs['git_sha'],input_sha=d.name,
            completion_sha=file_identity(d/'complete.json')['sha256']) for d in (old_full,old_raw,v1_raw)]
        current,_ = self.formal(self.f.new,history)
        self.store._load_state(self.f.cycle,self.state(previous))
        self.store._load_state(self.f.cycle,self.state(current))
        plan = self.f.cleaner.run()
        retained = {x['reference']['input_set_sha256']:x['reasons'] for x in plan['retained']}
        for directory in (old_full,old_raw,v1_raw):
            self.assertIn('formal_history_completion',retained[directory.name])
        self.assertIn('formal_current_or_recovery',retained[self.f.new.name])
        self.assertTrue(all('formal_dependency_unproven' not in why for why in retained.values()))
        for name in ('engine/method-lines.tsv','engine/jacoco.xml'):
            path = previous/name
            saved = path.read_bytes()
            path.unlink()
            with self.assertRaises(CoverageReportError):
                self.store._load_state(self.f.cycle,self.state(previous))
            self.assertFalse(self.f.cleaner.run()['candidates'])
            path.write_bytes(saved)
