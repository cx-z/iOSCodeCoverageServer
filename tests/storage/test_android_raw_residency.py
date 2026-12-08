"""MR-only raw reduction follows every complete independent read check."""

import copy
import json
import unittest
from unittest.mock import patch

from ioscoverage.storage.android_evidence import load, file_identity
from ioscoverage.storage.android_independent_contract import FORMAT as RAW
from ioscoverage.storage.android_fixed_contract import FORMAT as FIXED
from ioscoverage.storage.reports import CoverageReportStore, CoverageReportError
from tests.lifecycle import test_android_independent_cleanup as independent


class AndroidRawResidencyTests(unittest.TestCase):
    """Use tiny published full/raw and local/external completion-bound fixtures."""

    def fixture(self, raw=True, external=False):
        """Publish original facts into a new isolated runtime only."""
        f = independent.AndroidIndependentCleanupTests()
        f.independent_format = RAW if raw else None
        f.fixed_storage = FIXED if external else None
        f.setUp()
        self.addCleanup(f.doCleanups)
        return f, CoverageReportStore(f.paths.analysis_dir, None)

    def test_default_full_and_bounded_reads_preserve_all_other_facts(self):
        """Selection order, exact identities, source maps and full row facts survive."""
        for raw,external in ((False,False),(True,False),(True,True)):
            with self.subTest(raw=raw,external=external):
                f,store = self.fixture(raw,external)
                refs = f.refs()
                full = store.get_mr_evidence(f.cycle, {'coverage_engine':'jacoco'}, refs)
                bounded = store.get_mr_evidence(f.cycle, {'coverage_engine':'jacoco'}, refs,
                    android_coordinates={f.build:frozenset({('A.java',1)})})
                expected = copy.deepcopy(full)
                for item in expected:
                    item['payload']['lines'] = {key:row for key,row in item['payload']['lines'].items()
                                               if key == ('A.java',1)}
                self.assertEqual(bounded, expected)
                self.assertEqual(store.get_mr_evidence(f.cycle, {'coverage_engine':'jacoco'}, refs), full)
                empty = load(store, f.cycle, refs[0], line_coordinates=frozenset())
                self.assertEqual(empty['payload']['lines'], {})
                self.assertEqual(empty['export_sha256'],full[0]['export_sha256'])

    def test_unqueried_bad_json_duplicate_coordinates_and_sidecar_binding_reject(self):
        """A recomputed physical completion cannot hide unqueried logical damage."""
        f,store = self.fixture()
        directory = f.new
        raw = json.loads((directory/'line-evidence.json').read_bytes())
        duplicate = copy.deepcopy(raw)
        duplicate['lines'].append(copy.deepcopy(raw['lines'][-1]))
        index = json.loads((directory/'source-index.json').read_bytes())
        source = index['files'][0]
        classification = json.loads((directory/'source-classification.json').read_bytes())
        classification['files'] = [dict(source_root_id='main', path='A.java', module_id=':wrong',
            source_sha256=source['sha256'], lines={'999':'compiler_proven_declaration'})]
        for role,data in (('line-evidence.json',b'{"lines":['),
                          ('line-evidence.json',json.dumps(duplicate).encode()),
                          ('source-classification.json',json.dumps(classification).encode())):
            with self.subTest(role=role, data=data[:40]):
                path = directory/role
                marker = directory/'complete.json'
                saved,complete_bytes = path.read_bytes(),marker.read_bytes()
                path.write_bytes(data)
                complete = json.loads(complete_bytes)
                complete['outputs'][role] = file_identity(path)
                marker.write_text(json.dumps(complete))
                ref = next(r for r in f.refs() if r['input_set_sha256']==directory.name)
                with self.assertRaises((ValueError,CoverageReportError)):
                    load(store,f.cycle,ref,line_coordinates=frozenset())
                path.write_bytes(saved)
                marker.write_bytes(complete_bytes)
                repaired = next(r for r in f.refs() if r['input_set_sha256']==directory.name)
                self.assertEqual(len(load(store,f.cycle,repaired,line_coordinates={('A.java',1)})['payload']['lines']),1)

    def test_missing_truncated_replaced_roles_and_wrong_edges_reject_then_repair(self):
        """Even an empty query runs all physical and owner/reference validation."""
        f,store = self.fixture(external=True)
        ref = next(r for r in f.refs() if r['input_set_sha256']==f.new.name)
        for name in ('line-evidence.json','source-classification.json','inputs.json','fixed-reference.json','complete.json'):
            path = f.new/name
            saved = path.read_bytes()
            for data in (None,saved[:len(saved)//2],b'x'*len(saved)):
                with self.subTest(role=name,missing=data is None):
                    path.unlink()
                    if data is not None:path.write_bytes(data)
                    with self.assertRaises((ValueError,OSError,CoverageReportError)):
                        load(store,f.cycle,ref,line_coordinates=frozenset())
                    if path.exists():path.unlink()
                    path.write_bytes(saved)
            self.assertEqual(len(load(store,f.cycle,ref,line_coordinates={('A.java',1)})['payload']['lines']),1)
        with self.assertRaises((ValueError,OSError,CoverageReportError)):
            load(store,f.cycle,dict(ref,build_id='00000000-0000-0000-0000-000000000002'),line_coordinates=frozenset())

    def test_unqueried_ambiguous_source_and_post_inventory_damage_reject(self):
        """Reduction follows unique source ownership and post-inventory parsing."""
        f,store = self.fixture()
        ref = next(r for r in f.refs() if r['input_set_sha256']==f.new.name)
        path,marker = f.new/'source-index.json',f.new/'complete.json'
        saved,marker_bytes = path.read_bytes(),marker.read_bytes()
        index = json.loads(saved)
        index['files'].append(dict(index['files'][0],module_id=':other'))
        path.write_text(json.dumps(index))
        complete = json.loads(marker_bytes)
        complete['outputs']['source-index.json'] = file_identity(path)
        marker.write_text(json.dumps(complete))
        bad_ref = next(r for r in f.refs() if r['input_set_sha256']==f.new.name)
        with self.assertRaises((ValueError,CoverageReportError)):
            load(store,f.cycle,bad_ref,line_coordinates=frozenset())
        path.write_bytes(saved)
        marker.write_bytes(marker_bytes)
        sidecar = f.new/'source-classification.json'
        good = sidecar.read_bytes()
        validate = store._validate_result_directory

        def drift(*args,**kwargs):
            """Damage an unqueried sidecar after the real physical inventory pass."""
            result = validate(*args,**kwargs)
            sidecar.write_bytes(b'{')
            return result

        with patch.object(store,'_validate_result_directory',drift):
            with self.assertRaises((ValueError,CoverageReportError)):
                load(store,f.cycle,ref,line_coordinates=frozenset())
        sidecar.write_bytes(good)
        self.assertEqual(len(load(store,f.cycle,ref,line_coordinates={('A.java',1)})['payload']['lines']),1)
