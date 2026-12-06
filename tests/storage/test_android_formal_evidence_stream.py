"""Canonical streaming must preserve the codec, not just its aggregate counts."""

import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ioscoverage.analysis.android.publication import encoded
from ioscoverage.storage import android_formal_evidence as codec
from tests.storage import test_android_formal_evidence as fixture


class AndroidFormalEvidenceStreamTests(unittest.TestCase):
    def setUp(self):
        """Reuse real proof shapes with a positive row and a success/rejection prefix."""
        self.f = fixture.AndroidFormalEvidenceTests()
        self.f.setUp()

    def test_exact_bytes_roundtrip_types_order_unicode_and_empty_changes(self):
        """Both existing formats must keep canonical file bytes, proof and final LF."""
        raw,formal = copy.deepcopy((self.f.raw,self.f.formal))
        for rows in (raw,formal):
            for row in rows:
                row['path'] = '编码/Δ.java'
                for c in row['contributors']:c['class_name']='类🙂'
        for row in formal:
            for a in row['history_resolutions']:
                a['class_name']='类🙂'
                if 'reason' not in a['resolution']:
                    a['resolution'].update(class_name='类🙂',path=row['path'])
        rejected = copy.deepcopy(raw)
        for row in rejected:
            c=row['contributors'][0]
            row['history_resolutions']=[dict(class_name=c['class_name'],method=c['method'],
                resolution=dict(policy=self.f.inputs['history_policy'],reason='no_applicable_compiler_proof'))]
        for version in codec.FORMATS:
            for after in (raw,formal,rejected):
                with self.subTest(version=version,history=after is not raw),tempfile.TemporaryDirectory() as temporary:
                    inputs = dict(self.f.inputs,formal_format=version)
                    before = encoded([raw,after,inputs])
                    document = codec.encode(inputs,raw,after)
                    expected = encoded(document)+b'\n'
                    path=Path(temporary)/codec.OUTPUT
                    fsync=codec.os.fsync
                    def durable(fd):
                        self.assertEqual(path.read_bytes(),expected)
                        fsync(fd)
                    with patch.object(codec,'encode',side_effect=AssertionError('materialized writer')), \
                            patch.object(codec.os,'fsync',side_effect=durable) as synced:
                        codec.write(path,inputs,raw,after)
                    synced.assert_called_once()
                    self.assertEqual(path.read_bytes(),expected)
                    actual=json.loads(path.read_bytes())
                    restored=codec.decode(actual,inputs,raw)
                    full=encoded(dict(schema_version=1,coverage_engine='jacoco',lines=after))+b'\n'
                    self.assertEqual(encoded(restored)+b'\n',full)
                    self.assertEqual(actual['logical'],dict(size=len(full),sha256=hashlib.sha256(full).hexdigest()))
                    self.assertEqual(encoded([raw,after,inputs]),before)
                    with self.assertRaises(FileExistsError):codec.write(path,inputs,raw,after)
                    self.assertEqual(path.read_bytes(),expected)

    def test_late_invalid_row_leaves_only_private_prefix_without_fsync(self):
        """A later failure must expose early row writing, not accumulated changes."""
        formal=copy.deepcopy(self.f.formal)
        formal[-1]['missed']=False
        with tempfile.TemporaryDirectory() as temporary:
            path=Path(temporary)/codec.OUTPUT
            with patch.object(codec.os,'fsync') as synced:
                with self.assertRaises(ValueError):codec.write(path,self.f.inputs,self.f.raw,formal)
            synced.assert_not_called()
            data=path.read_bytes()
            self.assertIn(b'"raw_line":0',data)
            self.assertNotIn(b'"logical":',data)
            self.assertFalse((path.parent/'complete.json').exists())

    def test_fsync_failure_is_not_a_successful_write(self):
        """Even complete staged bytes may not be reported durable after fsync fails."""
        with tempfile.TemporaryDirectory() as temporary:
            path=Path(temporary)/codec.OUTPUT
            with patch.object(codec.os,'fsync',side_effect=OSError('injected overlay fsync')):
                with self.assertRaises(OSError):codec.write(path,self.f.inputs,self.f.raw,self.f.formal)
            self.assertTrue(path.exists())
            self.assertFalse((path.parent/'complete.json').exists())

    def test_many_duplicate_attempts_and_rejections_keep_full_ordered_proof(self):
        """A long duplicate-identity prefix and many rejected rows lose no attempt."""
        row=copy.deepcopy(self.f.raw[0])
        contributor=row['contributors'][0]
        row['contributors']=[dict(contributor,missed=0)]+[
            dict(contributor,class_id=str(index)) for index in range(2048)]
        raw=[row]+[dict(self.f.raw[0],line=index+2) for index in range(512)]
        formal=copy.deepcopy(raw)
        proof=self.f.formal[0]['history_resolutions'][0]
        rejection=dict(class_name=contributor['class_name'],method=contributor['method'],
            resolution=dict(policy=self.f.inputs['history_policy'],reason='no_applicable_compiler_proof'))
        formal[0]['history_resolutions']=[copy.deepcopy(proof) for _ in range(2047)]+[rejection]
        for after in formal[1:]:after['history_resolutions']=[rejection]
        inputs=self.f.inputs
        expected=encoded(codec.encode(inputs,raw,formal))+b'\n'
        with tempfile.TemporaryDirectory() as temporary:
            path=Path(temporary)/codec.OUTPUT
            codec.write(path,inputs,raw,formal)
            self.assertEqual(path.read_bytes(),expected)
            restored=codec.decode(json.loads(expected),inputs,raw)
            self.assertEqual(encoded(restored['lines']),encoded(formal))
            self.assertEqual(sum(len(r['history_resolutions']) for r in restored['lines']),2560)
