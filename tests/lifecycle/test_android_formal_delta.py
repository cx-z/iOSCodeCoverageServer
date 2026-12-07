"""Compact formal proofs retain full dependency, corruption and cleanup gates."""

import json
import copy

from ioscoverage.analysis.android.publication import file_identity
from ioscoverage.storage.android_formal_evidence import FORMAT,OUTPUT
from ioscoverage.storage.android_formal_contract import validate_outputs,resolve
from ioscoverage.storage.reports import CoverageReportError
from tests.lifecycle import test_android_formal_fixed_reference as formal
from tests.lifecycle import test_android_graph_reuse as shared


class AndroidFormalDeltaTests(formal.AndroidFormalFixedReferenceTests):
    """Run old/new local/gzip contracts and exact raw/fixed closure with delta."""

    formal_format = FORMAT

    def test_physical_descriptor_types_never_use_numeric_coercion(self):
        """Float-equivalent sizes and extra roles cannot satisfy the new contract."""
        directory,inputs = self.formal(self.f.new)
        outputs = self.store._load_json(directory/'complete.json')['outputs']
        for field in ('completion','export'):
            for value in (True,1.0,float(inputs['current_raw'][field]['size'])):
                bad = copy.deepcopy(inputs)
                bad['current_raw'][field]['size'] = value
                with self.subTest(field=field,value=value),self.assertRaises(ValueError):resolve(self.store,bad)
        for value in (True,float(outputs[OUTPUT]['size'])):
            bad = copy.deepcopy(outputs);bad[OUTPUT]['size'] = value
            with self.assertRaises(ValueError):validate_outputs(inputs,bad)
        bad = copy.deepcopy(outputs);bad[OUTPUT]['path'] = 'extra-role'
        with self.assertRaises(ValueError):validate_outputs(inputs,bad)

    def test_new_required_proof_and_mixed_representations(self):
        """The new complete proof replaces, rather than excuses, the old duty."""
        directory,inputs = self.formal(self.f.new)
        outputs = self.store._load_json(directory/'complete.json')['outputs']
        self.assertIn(OUTPUT,outputs)
        self.assertNotIn('formal-line-evidence.json',outputs)
        for bad in ({k:v for k,v in outputs.items() if k!=OUTPUT},
                    dict(outputs,**{'formal-line-evidence.json':{}})):
            with self.assertRaises(ValueError):validate_outputs(inputs,bad)
        marker = directory/'complete.json'
        complete = self.store._load_json(marker)
        path = directory/OUTPUT
        original = path.read_bytes()
        document = json.loads(original)
        # Rebind the physical completion to isolate the logical/owner gate.
        for change in (dict(line_count=True),dict(input_set_sha256='0'*64),dict(changes=[None]),
                       dict(logical=dict(size=0,sha256='0'*64))):
            path.write_text(json.dumps(dict(document,**change)))
            complete['outputs'][OUTPUT] = file_identity(path)
            marker.write_text(json.dumps(complete))
            with self.assertRaises(CoverageReportError):
                self.store._load_state(self.f.cycle,self.state(directory))
            self.assertFalse(self.f.cleaner.run()['candidates'])
        path.write_bytes(original)


class AndroidFormalDeltaSharedTests(shared.AndroidGraphReuseTests):
    """Nonempty apply and post-isolation keeper/object drift use compact formal."""

    def setUp(self):
        """Keep real graph reuse and publish formal under the new strict format."""
        super().setUp()
        self.publisher.formal_format = FORMAT


class AndroidFormalDeltaV1CompatibilityTests(AndroidFormalDeltaTests):
    """Retain delta/1 duties and complete read/recovery/cleanup validation."""
    from ioscoverage.storage.android_formal_evidence import LEGACY_FORMAT as formal_format


class AndroidFormalDeltaV2CompatibilityTests(AndroidFormalDeltaTests):
    """Keep delta/2 required outputs, raw/fixed closure and recovery intact."""
    from ioscoverage.storage.android_formal_evidence import POSITIONAL_FORMAT as formal_format
