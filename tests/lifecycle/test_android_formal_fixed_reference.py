"""Fixed-reference formal keeps exact physical dependencies and offline safety."""

import copy
import json

from ioscoverage.analysis.android.publication import file_identity,identity
from ioscoverage.analysis.android.structure_storage import FORMAT as GRAPH_FORMAT
from ioscoverage.storage.android_formal_contract import FIXED_FORMAT,current_inputs,resolve,validate_outputs,is_fixed_output
from ioscoverage.storage.android_independent_contract import INTERMEDIATE_STORAGE
from ioscoverage.storage.reports import CoverageReportError
from tests.lifecycle import test_android_formal_raw_reference as formal


class AndroidFormalFixedReferenceTests(formal.AndroidFormalRawReferenceTests):
    """Repeat nonempty apply, keeper drift, recovery, mixed graph and raw tests."""

    formal_format = FIXED_FORMAT
    intermediate_storage = INTERMEDIATE_STORAGE

    def test_external_roles_are_absent_locally_and_all_are_mandatory(self):
        """Every reference role rejects missing, truncated and equal-size corrupt bytes."""
        packed = self.f.publish(dict(json.loads((self.f.new/'inputs.json').read_bytes()),
            structure_storage=GRAPH_FORMAT))
        directory,inputs = self.formal(packed)
        marker = file_identity(directory/'complete.json')
        outputs = json.loads((directory/'complete.json').read_bytes())['outputs']
        self.assertFalse(any(is_fixed_output(n) for n in outputs))
        self.assertFalse(any(is_fixed_output(p.relative_to(directory).as_posix()) for p in directory.rglob('*')))
        self.assertIn('source-classification.json',outputs)
        self.assertIn('engine/merged.exec',outputs)
        validate_outputs(inputs,outputs)
        roles = [p for p in packed.rglob('*') if p.is_file() and is_fixed_output(p.relative_to(packed).as_posix())]
        self.assertEqual(len(roles),7)
        for path in roles:
            saved = path.read_bytes()
            for damage in ('missing','truncate','corrupt'):
                with self.subTest(role=path.name,damage=damage):
                    path.unlink()
                    if damage == 'truncate':path.write_bytes(saved[:len(saved)//2])
                    elif damage == 'corrupt':path.write_bytes(b'x'*len(saved))
                    with self.assertRaises((ValueError,CoverageReportError)):
                        resolve(self.store,inputs,full=False)
                    with self.assertRaises(CoverageReportError):
                        self.store._load_state(self.f.cycle,self.state(directory))
                    self.assertFalse(self.f.cleaner.run()['candidates'])
                    self.assertEqual(file_identity(directory/'complete.json'),marker)
                    if path.exists():path.unlink()
                    path.write_bytes(saved)
        self.store._load_state(self.f.cycle,self.state(directory))
        for name in ('source-index.json','engine/method-structure.tsv','source-snapshots/extra'):
            with self.assertRaises(ValueError):validate_outputs(inputs,dict(outputs,**{name:{}}))

    def test_logical_descriptor_mismatch_rejects_even_with_rebound_physical_completion(self):
        """Physical SHA binding never replaces logical graph validation."""
        packed = self.f.publish(dict(json.loads((self.f.new/'inputs.json').read_bytes()),
            structure_storage=GRAPH_FORMAT))
        _,inputs = self.formal(packed)
        descriptor = packed/'engine/method-structure.tsv.storage.json'
        meta = json.loads(descriptor.read_bytes())
        meta['logical_sha256'] = '0'*64
        descriptor.write_text(json.dumps(meta))
        marker = packed/'complete.json'
        complete = json.loads(marker.read_bytes())
        complete['outputs'][descriptor.relative_to(packed).as_posix()] = file_identity(descriptor)
        marker.write_text(json.dumps(complete))
        rebound = copy.deepcopy(inputs)
        rebound['current_raw']['completion'] = file_identity(marker)
        for full in (False,True):
            with self.subTest(full=full),self.assertRaises(ValueError):resolve(self.store,rebound,full=full)

    def test_unlisted_fixed_path_and_symlink_cannot_supply_a_role(self):
        """No arbitrary path, local mirror or equal newer independent can rescue it."""
        directory,inputs = self.formal(self.f.old)
        path = self.f.old/'source-index.json'
        saved = path.read_bytes()
        path.unlink()
        path.symlink_to(self.f.new/'source-index.json')
        with self.assertRaises((ValueError,CoverageReportError)):resolve(self.store,inputs,full=False)
        path.unlink()
        path.write_bytes(saved)
        bad = copy.deepcopy(inputs)
        bad['current_raw']['path'] = str(self.f.new)
        with self.assertRaises(ValueError):resolve(self.store,bad)
        self.assertEqual(identity(current_inputs(inputs)),self.f.old.name)
