"""File streaming preserves compiler proof data and rejection semantics."""

import base64
from pathlib import Path
import tempfile
import unittest

from ioscoverage.analysis.android.structure import methods


class AndroidStructureStreamTests(unittest.TestCase):
    def test_stream_and_text_preserve_all_graph_fields(self):
        """Empty handler fields, operands, edges and unavailable flags survive IO."""
        key = base64.b64encode(b"sample()I").decode()
        operand = base64.b64encode(bytes.fromhex("00000003")).decode()
        text = (f"M\tOwner\t{key}\t9\t\nI\tOwner\t{key}\t0\t1\t{operand}\t0\n"
                f"R\tOwner\t{key}\t0\t1\nD\tOwner\t{key}\t0\t0\n"
                f"E\tOwner\t{key}\t0\t0\tnormal\nG\tOwner\t{key}\tbudget\n")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "methods.tsv"
            path.write_text(text)
            expected = methods(text)
            self.assertEqual(methods(path), expected)
            self.assertEqual(methods(iter(text.splitlines(True))), expected)
            for invalid in (text + text, text + "invalid\n"):
                path.write_text(invalid)
                with self.assertRaises((ValueError, IndexError)):
                    methods(path)
