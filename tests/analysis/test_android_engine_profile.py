"""Real installed engine bytes, provenance and classpath shadowing rejection."""

import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from ioscoverage.analysis.android.toolchain import verify_helper

HELPER = Path(__file__).resolve().parents[3] / 'android_sdk/helper/build/install/android-coverage-helper'


@unittest.skipUnless((HELPER / 'engine.json').is_file(),'build the locked Android helper installDist first')
class AndroidEngineProfileTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name) / 'engine'
        shutil.copytree(HELPER,self.home)
        self.manifest = json.loads((self.home / 'engine.json').read_bytes())

    def write_manifest(self):
        (self.home / 'engine.json').write_text(json.dumps(self.manifest))

    def test_actual_profile_has_locked_derived_core(self):
        actual = verify_helper(self.home)
        profile = actual['profile']
        self.assertEqual(profile['id'],'jacoco-0.8.16-asm-bounds-v1')
        self.assertEqual(actual['jars'][profile['patched_core_filename']],profile['patched_core_sha256'])

    def test_changed_derived_bytes_rejected(self):
        path = self.home / 'lib' / self.manifest['profile']['patched_core_filename']
        path.write_bytes(path.read_bytes()+b'changed')
        with self.assertRaises(ValueError):verify_helper(self.home)

    def test_changed_upstream_lineage_rejected(self):
        path = self.home / 'upstream/org.jacoco.core-0.8.16.jar'
        path.write_bytes(path.read_bytes()+b'changed')
        with self.assertRaises(ValueError):verify_helper(self.home)

    def test_budget_cannot_be_relabelled_in_manifest(self):
        self.manifest['profile']['operations'] = 1
        self.write_manifest()
        with self.assertRaises(ValueError):verify_helper(self.home)

    def test_source_identity_change_rejected(self):
        self.manifest['sources']['src/main/java/platform/coverage/EngineBudgetPatch.java'] = '0'*64
        self.write_manifest()
        with self.assertRaises(ValueError):verify_helper(self.home)

    def test_upstream_cannot_shadow_derived_core(self):
        name = 'org.jacoco.core-0.8.16.jar'
        source = self.home / 'upstream' / name
        shutil.copyfile(source,self.home / 'lib' / name)
        self.manifest['jars'][name] = hashlib.sha256(source.read_bytes()).hexdigest()
        self.write_manifest()
        with self.assertRaises(ValueError):verify_helper(self.home)

    def test_unknown_classpath_jar_rejected_even_with_matching_manifest(self):
        path = self.home / 'lib/unknown.jar'
        path.write_bytes(b'not an allowed dependency')
        self.manifest['jars'][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        self.write_manifest()
        with self.assertRaises(ValueError):verify_helper(self.home)


if __name__ == '__main__':unittest.main()
