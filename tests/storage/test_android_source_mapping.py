"""Raw compiler bytes prove SMAP aliases; basename collisions cannot invent source."""

from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from ioscoverage.storage.android_class import class_identity
from ioscoverage.storage.android_source_mapping import source_mappings
from ioscoverage.storage.common import CoverageStoreError
from ioscoverage.storage.android_smap import kotlin_map


def with_smap(raw,text):
    """Append a real class-level SourceDebugExtension attribute for compiler-byte controls."""
    count = struct.unpack_from('>H',raw,8)[0]
    position,index = 10,1
    sizes = {3:4,4:4,5:8,6:8,7:2,8:2,9:4,10:4,11:4,12:4,15:3,16:2,17:4,18:4,19:2,20:2}
    while index < count:
        tag = raw[position];position+=1
        if tag == 1:
            size = struct.unpack_from('>H',raw,position)[0];position+=2+size
        else:position+=sizes[tag]
        index+=2 if tag in (5,6) else 1
    name = b'SourceDebugExtension'
    constant = b'\x01'+struct.pack('>H',len(name))+name
    raw = raw[:8]+struct.pack('>H',count+1)+raw[10:position]+constant+raw[position:]
    position+=len(constant)+6
    interface_count = struct.unpack_from('>H',raw,position)[0];position+=2+interface_count*2
    for kind in range(2):
        members = struct.unpack_from('>H',raw,position)[0];position+=2
        for _ in range(members):
            position+=6
            attributes = struct.unpack_from('>H',raw,position)[0];position+=2
            for _ in range(attributes):
                size = struct.unpack_from('>I',raw,position+2)[0];position+=6+size
    attributes = struct.unpack_from('>H',raw,position)[0]
    payload = text.encode()
    return raw[:position]+struct.pack('>H',attributes+1)+raw[position+2:]+struct.pack('>HI',count,len(payload))+payload


class AndroidSourceMappingTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        (root/'A.java').write_text('class External { int x() { return 1; } } class Inline { int y() { return 2; } }')
        (root/'B.java').write_text('class Caller { int z() { return 3; } }')
        subprocess.run(['/Applications/Android Studio.app/Contents/jbr/Contents/Home/bin/javac','-g',str(root/'A.java'),str(root/'B.java')],check=True,capture_output=True)
        self.smap = 'SMAP\nA.java\nKotlin\n*S Kotlin\n*F\n+ 1 A.java\nExternal\n+ 2 B.java\nCaller\n*L\n1#1:1\n1#2:2\n*E\n'
        self.raw = {name:(root/(name+'.class')).read_bytes() for name in ('External','Inline','Caller')}
        self.inline_original = self.raw['Inline']
        self.raw['Inline'] = with_smap(self.raw['Inline'],self.smap)
        self.classes = {name:dict(name=name,archive_path=name,source_root_id=None,source_path=None,source_module_id=None,
            module_id=':app' if name != 'External' else 'external:dependency',source_status='inline/no_source' if name == 'Inline' else 'external/no_source') for name in self.raw}
        self.classes['Caller'].update(source_status='bound',source_root_id='main',source_path='app/B.java',source_module_id=':app')

    def test_external_inline_preserves_fixed_caller_without_fabricating_library_source(self):
        result = source_mappings(self.classes['Inline'],self.classes,self.raw.__getitem__)
        self.assertEqual(result['1']['source_status'],'external/no_source')
        self.assertEqual(result['2']['source_path'],'app/B.java')
        self.assertEqual(result['2']['source_module_id'],':app')

    def test_missing_alias_and_false_primary_source_are_rejected(self):
        with self.assertRaises(ValueError):
            source_mappings(self.classes['Inline'],{k:v for k,v in self.classes.items() if k != 'External'},self.raw.__getitem__)
        self.classes['Inline'].update(source_status='bound',source_root_id='main',source_path='app/A.java',source_module_id=':app')
        with self.assertRaises(ValueError):
            source_mappings(self.classes['Inline'],self.classes,self.raw.__getitem__)

    def test_external_inline_lambda_with_no_caller_rows_stays_source_less(self):
        smap = self.smap.replace('+ 2 B.java\nCaller\n','').replace('1#2:2\n','')
        self.raw['Inline'] = with_smap(self.inline_original,smap)
        result = source_mappings(self.classes['Inline'],self.classes,self.raw.__getitem__)
        self.assertEqual([v['source_status'] for v in result.values()],['external/no_source'])

    def test_duplicate_debug_attribute_is_rejected(self):
        with self.assertRaises(CoverageStoreError):
            class_identity(with_smap(self.raw['Inline'],self.smap),debug=True)

    def test_interval_lookup_preserves_repeat_step_without_expanding_rows(self):
        _,mapping = kotlin_map('SMAP\nA\nKotlin\n*S Kotlin\n*F\n1 A\n*L\n10#1,2:100,3\n*E')
        self.assertEqual(mapping[100],(1,10));self.assertEqual(mapping[102],(1,10))
        self.assertEqual(mapping[103],(1,11));self.assertEqual(mapping[105],(1,11))
        self.assertNotIn(106,mapping)


if __name__ == '__main__':unittest.main()
