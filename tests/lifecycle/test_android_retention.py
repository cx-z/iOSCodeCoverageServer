"""Non-LLVM inputs must never authorize LLVM compaction, even with old results."""

import hashlib
import unittest
from unittest.mock import patch

from ioscoverage.lifecycle.cleanup import RuntimeDataCleaner
from tests.lifecycle.test_runtime_cleanup import CleanupFixture


class AndroidRetentionTests(unittest.TestCase):
    def test_non_llvm_cycle_preserves_all_inputs_results_and_independent_evidence(self):
        """Exercise dry-run/apply with a convincing LLVM graph and foreign engine."""
        for platform, engine in (("android", "jacoco"), ("ios", "future"), ("future", "llvm")):
            with self.subTest(platform=platform, engine=engine):
                fixture = CleanupFixture()
                try:
                    independent = fixture.paths.analysis_dir / "android-build" / fixture.cycle_id / fixture.build_id / ("a" * 64)
                    independent.mkdir(parents=True)
                    (independent / "complete.json").write_bytes(b"unproven completion must also be retained")
                    (fixture.build_dir / "artifacts" / "app.apk").write_bytes(b"apk")
                    (fixture.run_dir / "payload.exec").write_bytes(b"pending exec")
                    cleaner = RuntimeDataCleaner(fixture.paths)
                    snapshot = cleaner._snapshot()
                    snapshot["builds"][0].update(platform=platform, coverage_engine=engine)

                    def identities():
                        return {str(p.relative_to(fixture.paths.root)): hashlib.sha256(p.read_bytes()).hexdigest()
                                for root in (fixture.paths.data_dir, fixture.paths.analysis_dir)
                                for p in root.rglob("*") if p.is_file()}

                    before = identities()
                    with patch.object(cleaner, "_snapshot", return_value=snapshot):
                        for apply in (False, True):
                            result = cleaner.run(apply=apply)
                            self.assertEqual(result["planned_release_bytes"], 0)
                            self.assertEqual(result["released_bytes"], 0)
                            self.assertIn("engine_inputs_retained", [item["reason"] for item in result["skipped"]])
                            self.assertEqual(identities(), before)
                finally:
                    fixture.close()
