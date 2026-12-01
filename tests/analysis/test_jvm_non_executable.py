"""JVM lexical exclusions must not hide literal payload or executable instructions."""

import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest

from ioscoverage.analysis.android.analyzer import AndroidCycleAnalyzer
from ioscoverage.analysis.android.build_sources import publish_sources
from ioscoverage.analysis.mapping.source_non_executable import non_executable_lines


class JVMNonExecutableTests(unittest.TestCase):
    def test_java_and_kotlin_comments_and_blank_rows(self):
        """Only empty/comment rows are proven, including a complete multiline comment."""
        source = 'package sample;\n\n/* documentation\n\n */\ncall(); // code\n// comment\nclass Model {}\n'
        for path in ('Model.java', 'Model.kt'):
            self.assertEqual(set(non_executable_lines(path, source)), {1, 2, 3, 4, 5, 7})

    def test_kotlin_nested_comments_and_java_non_nested_comments(self):
        """The two languages disagree on nested comment ownership."""
        source = '/* outer\n /* nested */\n call()\n */\nrun()\n'
        self.assertEqual(set(non_executable_lines('Model.kt', source)), {1, 2, 3, 4})
        self.assertEqual(set(non_executable_lines('Model.java', source)), {1, 2})

    def test_multiline_literals_do_not_turn_payload_gray(self):
        """Comment markers and blank rows inside raw strings/text blocks remain data."""
        source = 'val text = """\n// payload\n\n/* payload */\n"""\n// actual comment\n\n'
        for path in ('Model.kt', 'Model.java'):
            self.assertEqual(set(non_executable_lines(path, source)), {6, 7})

    def test_kotlin_interpolation_can_contain_nested_quoted_code(self):
        """Nested strings and lambda braces cannot prematurely end a template."""
        source = ('val text = """${run {\n'
                  ' val nested = "${call("// not a comment")}"\n'
                  ' /* inside template */\n\n'
                  ' nested\n}}\n// still payload\n\n"""\n// actual comment\n')
        self.assertEqual(set(non_executable_lines('Model.kt', source)), {10})

    def test_quotes_backtick_identifiers_and_unicode_translation_fail_closed(self):
        """Quoted comment markers are code; Java pre-lexical escapes remain unclassified."""
        source = 'val `// name` = "/* not a comment */"\nval char = \'\\\'\'\n// comment\n'
        self.assertEqual(set(non_executable_lines('Model.kt', source)), {3})
        self.assertEqual(non_executable_lines('Model.java', '\\u002f\\u002a\n\nrun();\n'), {})

    def test_declarations_and_unresolved_executable_rows_are_not_guessed(self):
        """Missing instructions do not establish a syntax-only declaration or brace."""
        source = 'package sample\nimport sample.Model\nclass Model {\n fun run() = call()\n}\n'
        self.assertEqual(set(non_executable_lines('Model.kt', source)), {1, 2})

    def test_full_build_keeps_root_identity_and_measured_partial_priority(self):
        """A mapped row remains measured even if its source spelling looks empty."""
        files = [dict(source_root_id=root, path='Model.kt', archive_path=root,
                      sha256='a'*64, module_id=':'+root) for root in ('main', 'child')]
        bundle = {'source-index.json': json.dumps(dict(files=files)).encode(),
                  'main': b'// comment\n\ncall()\n', 'child': b'// comment\n\ncall()\n'}
        evidence = [dict(source_root_id='main', path='Model.kt', line=2, state='uncovered', covered=1, missed=1)]
        with tempfile.TemporaryDirectory() as temporary:
            summaries = publish_sources(Path(temporary), bundle, evidence)
            by_root = {item['source_root_id']: item for item in summaries}
            self.assertEqual((by_root['main']['not_measurable'], by_root['main']['uncovered'],
                              by_root['main']['unknown']), (1, 1, 1))
            self.assertEqual((by_root['child']['not_measurable'], by_root['child']['unknown']), (2, 1))

    def test_formal_diff_uses_fixed_complete_source_and_keeps_instruction_counts(self):
        """Formal comments become gray, code with missing mapping stays unknown, partial stays red."""
        source = '// comment\n\ncall()\nmissing()\n'
        patch = 'diff --git a/Model.kt b/Model.kt\nnew file mode 100644\n--- /dev/null\n+++ b/Model.kt\n@@ -0,0 +1,4 @@\n+// comment\n+\n+call()\n+missing()\n'
        repository = SimpleNamespace(diff_text=lambda *args: ('A\0Model.kt\0', patch),
                                     source=lambda *args: source, gitlink_commit=lambda *args: None)
        bundle = {'source-index.json': json.dumps(dict(roots=[dict(source_root_id='main', kind='main')])).encode()}
        item = dict(source_root_id='main', path='Model.kt', line=3, state='uncovered', covered=1, missed=1)
        manifest = dict(merge_base_sha='a'*40, git_sha='b'*40, build_id='build')
        analyzer = AndroidCycleAnalyzer(SimpleNamespace(analysis_root=Path('/unused/analysis')))
        lines, counts, _ = analyzer._diff(repository, manifest, bundle, [item], 'c'*64)
        self.assertEqual([row['state'] for row in lines], ['not_measurable', 'not_measurable', 'uncovered', 'unknown'])
        self.assertEqual((counts['measurable'], counts['not_measurable'], counts['unknown']), (1, 2, 1))
