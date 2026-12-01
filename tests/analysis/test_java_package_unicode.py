"""Java package ownership uses translated input; physical-line exclusions never do."""

import unittest

from ioscoverage.analysis.mapping.jvm_source_non_executable import (
    declared_package, non_executable_lines, compiler_candidates, _translate_java_unicode,
)


class JavaPackageUnicodeTests(unittest.TestCase):
    def test_normal_package_with_unicode_literals_and_comments_in_body(self):
        """A valid character escape, escaped backslash or comment cannot erase package ownership."""
        bodies = [r"char lower = '\u001f';",r'String literal = "\\u12G4";',
                  r'// \u0041',r'// \u005cu12G4']
        for body in bodies:
            with self.subTest(body=body):
                source = 'package fixture;\nclass A {\n'+body+'\n}\n'
                self.assertEqual(declared_package('A.java',source),'fixture')

    def test_translation_precedes_comments_and_package_tokenization(self):
        """Escapes can create keywords, comments and actual CR/LF line terminators."""
        cases = [
            (r'p\u0061ckage f\u0069xture;', 'fixture'),
            (r'package f\uuuu0069xture;', 'fixture'),
            (r'\u002f\u002a package decoy; \u002a\u002f'+'\npackage fixture;', 'fixture'),
            (r'// hidden\u000apackage fixture;', 'fixture'),
            (r'// hidden\u000d\u000apackage fixture;', 'fixture'),
            (r'// hidden\\u000apackage decoy;'+'\npackage fixture;', 'fixture'),
            (r'// hidden\\\u000apackage decoy;'+'\npackage fixture;', None),
            (r'\u002f\u002f package decoy;', ''),
            (r'// not a Java line terminator\u2028package decoy;'+'\npackage fixture;', 'fixture'),
        ]
        for source,expected in cases:
            with self.subTest(source=source):
                self.assertEqual(declared_package('A.java',source),expected)

    def test_jls_escape_eligibility_and_non_recursive_examples(self):
        """Use JLS 3.3 examples to distinguish translation from a blanket replacement."""
        cases = [
            (r'\\u005a',r'\\u005a'),
            (r'\u005cu005a',r'\u005a'),
            (r'\u005c\u005a','\\Z'),
            (r'\\\u006e',r'\\n'),
            (r'\u005c\u005c\u006e',r'\\n'),
            (r'\u005c\\u005a',r'\\Z'),
            (r'\\u12G4',r'\\u12G4'),
            (r'\uuuu0041','A'),
        ]
        for source,expected in cases:
            with self.subTest(source=source):
                self.assertEqual(_translate_java_unicode(source),expected)

    def test_malformed_eligible_escapes_never_prove_ownership(self):
        """Incomplete/non-hex eligible escapes are compiler errors, including in comments."""
        for escape in (r'\u',r'\uu12',r'\u12G4',r'\u１２３４'):
            with self.subTest(escape=escape):
                self.assertIsNone(declared_package('A.java','package fixture;\n// '+escape))

    def test_classification_still_declines_original_java_escape_files(self):
        """Translated logical lines must never authorize gray states on physical source rows."""
        source = r'// \u000apackage fixture;'+'\n\nclass A {\n}\n'
        self.assertEqual(declared_package('A.java',source),'fixture')
        self.assertEqual(non_executable_lines('A.java',source),{})
        self.assertEqual(compiler_candidates('A.java',source),{})

    def test_kotlin_does_not_use_java_prelexical_translation(self):
        """Kotlin literals remain opaque and a Unicode-spelled keyword is not a Java package."""
        self.assertEqual(declared_package('A.kt','package fixture\nval s = "\\u12G4"\n'),'fixture')
        self.assertNotEqual(declared_package('A.kt',r'p\u0061ckage fixture'), 'fixture')
