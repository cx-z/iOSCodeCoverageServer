"""Reusable graph proofs bind the exact descriptor and consumed gzip stream."""

import gzip
import hashlib
import json
import unittest
from unittest.mock import patch

from ioscoverage.analysis.android import structure_storage as storage
from ioscoverage.analysis.android.publication import file_identity
from tests.analysis import test_android_structure_storage as fixture


class AndroidStructureByteBindingTests(unittest.TestCase):
    """Use real codec input/EOF checks on small invocation-owned files."""

    def setUp(self):
        """Freeze the expected physical roles before any replacement injection."""
        self.f=fixture.AndroidStructureStorageTests();self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.path=self.f.path
        storage.compress(self.path)
        self.packed=self.path.with_suffix('.tsv.gz')
        self.descriptor=self.path.with_suffix('.tsv.storage.json')
        self.expected=dict(gzip=file_identity(self.packed),descriptor=file_identity(self.descriptor))

    def test_actual_descriptor_bytes_are_checked_without_json_normalization(self):
        """Equivalent JSON from different physical bytes cannot seed the old proof."""
        metadata=json.loads(self.descriptor.read_bytes())
        self.descriptor.write_text(json.dumps(metadata,indent=2))
        self.assertEqual(list(storage.rows(self.path)),self.f.text.splitlines(True))
        with self.assertRaisesRegex(ValueError,'descriptor physical bytes differ'):
            list(storage.rows(self.path,expected_physical=self.expected))

    def test_actual_gzip_representation_is_checked_even_when_logical_bytes_match(self):
        """Another gzip header cannot borrow the completion-bound representation."""
        self.packed.write_bytes(gzip.compress(self.f.text.encode(),compresslevel=1,mtime=123))
        self.assertEqual(list(storage.rows(self.path)),self.f.text.splitlines(True))
        with self.assertRaisesRegex(ValueError,'physical'):
            list(storage.rows(self.path,expected_physical=self.expected))

    def test_all_members_padding_empty_utf8_and_crlf_are_bound_through_eof(self):
        """Hash every physical byte while retaining the existing logical contract."""
        for raw in (b'',self.f.text.encode(),'one\r\n测试\n'.encode()):
            with self.subTest(raw=raw):
                wire=gzip.compress(raw,mtime=0)+gzip.compress(b'',mtime=1)+b'\x00'*17
                self.packed.write_bytes(wire)
                self.descriptor.write_text(json.dumps(dict(schema_version=1,format=storage.FORMAT,
                    logical_size=len(raw),logical_sha256=hashlib.sha256(raw).hexdigest())))
                expected=dict(gzip=file_identity(self.packed),descriptor=file_identity(self.descriptor))
                self.assertEqual(''.join(storage.rows(self.path,expected_physical=expected)),raw.decode().replace('\r\n','\n'))
                wrong=dict(expected,gzip=dict(expected['gzip'],size=len(wire)+1))
                with self.assertRaisesRegex(ValueError,'physical bytes differ'):
                    list(storage.rows(self.path,expected_physical=wrong))

    def test_partial_stream_and_plain_fallback_cannot_complete_a_bound_proof(self):
        """No early consumer exit or temporary plain representation grants success."""
        with patch.object(storage._PhysicalReader,'validate',wraps=storage._PhysicalReader.validate) as checked:
            stream=storage.rows(self.path,expected_physical=self.expected)
            next(stream);stream.close()
            self.assertEqual(checked.call_count,0)
        self.packed.unlink();self.descriptor.unlink();self.path.write_text(self.f.text)
        with self.assertRaisesRegex(ValueError,'requires gzip'):
            list(storage.rows(self.path,expected_physical=self.expected))
        self.assertEqual(list(storage.rows(self.path)),self.f.text.splitlines(True))

    def test_descriptor_restored_immediately_after_read_still_rejects(self):
        """Hash the bytes returned by read, even after the path is already A again."""
        from contextlib import contextmanager
        from pathlib import Path
        from types import SimpleNamespace
        valid=self.descriptor.read_bytes()
        value=json.loads(valid);value['logical_sha256']='0'*64
        invalid=json.dumps(value).encode()
        self.descriptor.write_bytes(invalid)
        expected=dict(self.expected,descriptor=file_identity(self.descriptor))
        original=Path.open
        def opened(path,*args,**kwargs):
            """Only the descriptor read sees B; all path hashes see restored A."""
            source=original(path,*args,**kwargs)
            mode=args[0] if args else kwargs.get('mode','r')
            if path!=self.descriptor or mode!='rb':return source
            def read(size):
                """Restore A before returning the immutable B bytes to the codec."""
                self.descriptor.write_bytes(valid)
                try:return source.read(size)
                finally:self.descriptor.write_bytes(invalid)
            @contextmanager
            def borrowed():
                """Keep the actual opened descriptor handle invocation-owned."""
                with source:yield SimpleNamespace(read=read)
            return borrowed()
        with patch.object(Path,'open',opened):
            self.assertEqual(list(storage.rows(self.path)),self.f.text.splitlines(True))
            with self.assertRaisesRegex(ValueError,'descriptor physical bytes differ'):
                list(storage.rows(self.path,expected_physical=expected))
        self.assertEqual(self.descriptor.read_bytes(),invalid)
        with self.assertRaises(ValueError):list(storage.rows(self.path))

    def test_gzip_restored_at_decoder_exit_still_rejects_consumed_bytes(self):
        """Rehashing the path after decoder exit cannot prove its actual stream."""
        from contextlib import contextmanager
        valid=self.packed.read_bytes()
        invalid=gzip.compress(self.f.text.encode()+b'\n',compresslevel=1,mtime=0)
        self.packed.write_bytes(invalid)
        expected=dict(self.expected,gzip=file_identity(self.packed))
        original=gzip.GzipFile
        @contextmanager
        def decoded(*args,**kwargs):
            """Change the already-open inode for decoding, then restore A on exit."""
            self.packed.write_bytes(valid)
            try:
                with original(*args,**kwargs) as stream:yield stream
            finally:self.packed.write_bytes(invalid)
        with patch.object(storage.gzip,'GzipFile',decoded):
            self.assertEqual(list(storage.rows(self.path)),self.f.text.splitlines(True))
            with self.assertRaisesRegex(ValueError,'physical'):
                list(storage.rows(self.path,expected_physical=expected))
        self.assertEqual(self.packed.read_bytes(),invalid)
        with self.assertRaises(ValueError):list(storage.rows(self.path))
