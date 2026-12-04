"""Exact physical output inventories for shared completion validation."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from ioscoverage.storage.reports import CoverageReportError, CoverageReportStore


class ReportCompletionTests(unittest.TestCase):
    """Distinguish the root marker from ordinary nested files with its name."""

    def setUp(self):
        """Create a completed result entirely inside an isolated temporary root."""

        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.store = CoverageReportStore(self.directory, None)
        self.outputs = {}
        self._complete()

    def _complete(self, completion_name="complete.json"):
        """Write the marker separately from its explicitly declared outputs."""

        completion = {
            "status": "complete", "input_sha256": "a" * 64,
            "outputs": self.outputs,
        }
        (self.directory / completion_name).write_text(json.dumps(completion))

    def _validate(self, completion_name="complete.json"):
        """Use the shared validator used by reports and Android fixed objects."""

        return self.store._validate_result_directory(
            self.directory, completion_name, "input_sha256", "a" * 64,
        )

    def test_only_root_completion_is_excluded(self):
        """Root markers are valid without declaring themselves as outputs."""

        self.assertEqual(self._validate()["outputs"], {})

    def test_undeclared_nested_files_are_rejected(self):
        """Nested markers and the ordinary-file control both change the inventory."""

        engine = self.directory / "engine"
        engine.mkdir()
        for name in ("complete.json", "unexpected.json"):
            with self.subTest(name=name):
                path = engine / name
                path.write_bytes(b"undeclared")
                try:
                    with self.assertRaises(CoverageReportError) as raised:
                        self._validate()
                    self.assertEqual(raised.exception.code, "report_completion_invalid")
                    self.assertEqual(raised.exception.message, "Coverage output set changed")
                finally:
                    path.unlink()
                self._validate()

    def test_declared_nested_completion_is_verified(self):
        """A declared nested marker is an ordinary hash-bound output."""

        path = self.directory / "engine" / "complete.json"
        path.parent.mkdir()
        payload = b"nested output"
        path.write_bytes(payload)
        self.outputs["engine/complete.json"] = {
            "size": len(payload), "sha256": hashlib.sha256(payload).hexdigest(),
        }
        self._complete()
        self.assertEqual(self._validate()["outputs"], self.outputs)
        path.write_bytes(b"x" * len(payload))
        with self.assertRaises(CoverageReportError) as raised:
            self._validate()
        self.assertEqual(raised.exception.message, "Coverage output changed")

    def test_custom_completion_name_also_excludes_only_root(self):
        """The marker parameter never exempts nested files with the same name."""

        (self.directory / "complete.json").unlink()
        name = "diff-complete.json"
        self._complete(name)
        self._validate(name)
        path = self.directory / "engine" / name
        path.parent.mkdir()
        path.write_bytes(b"undeclared")
        with self.assertRaises(CoverageReportError) as raised:
            self._validate(name)
        self.assertEqual(raised.exception.code, "report_completion_invalid")
