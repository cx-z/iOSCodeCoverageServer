"""Owned Android diagnostics, exact expiry, and the existing A07 proof boundary."""

import errno
import json
import os
import stat
import sys
import shutil
import tempfile
import unittest
import uuid
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from ioscoverage.analysis.android.publication import file_identity, write
from ioscoverage.analysis.orchestrator import CycleAnalysisOrchestrationError
from ioscoverage.analysis.process_orchestrator import ProcessCycleAnalysisOrchestrator
from ioscoverage.lifecycle.analysis_diagnostics import (
    AnalysisDiagnosticRetention, RETENTION_SECONDS, finish_attempt,
    managed_failed_inputs, recover_stopped_attempts, workspace,
)
from ioscoverage.lifecycle.runtime_lock import RuntimeProcessLock
from ioscoverage.runtime import RuntimeConfigurationError, RuntimePaths
from ioscoverage.storage.android_independent_contract import FORMAT
from ioscoverage.storage.reports import CoverageReportStore
from tests.lifecycle import test_android_independent_cleanup as independent
from tests.lifecycle import test_android_formal_raw_reference as formal


class AnalysisDiagnosticRetentionTests(unittest.TestCase):
    def test_restart_archives_owned_stage_and_expires_only_its_attachments(self):
        """Keep the failure record and leave unknown staging outside age-based cleanup."""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve() / "analysis"
            cycle = str(uuid.uuid4())
            active = workspace(root, cycle, uuid.uuid4().hex)
            attached = active / "attachments/android-work"
            attached.mkdir(parents=True)
            write(attached / "inputs.json", dict(cycle_id=cycle))
            unknown = root / ".staging/android-unowned"
            unknown.mkdir()
            (unknown / "partial").touch()
            with RuntimeProcessLock(root.parent / "state/server.lock"):
                recover_stopped_attempts(root)
            self.assertFalse(active.exists())
            self.assertTrue((unknown / "partial").exists())
            archive = root / ".failed" / active.name
            record = archive / "failure.json"
            failure = json.loads(record.read_bytes())
            self.assertEqual(failure["error"], "analysis_interrupted")
            before = file_identity(record)
            due = datetime.fromisoformat(failure["failed_at"]).timestamp() + RETENTION_SECONDS
            self.assertEqual(len(list(managed_failed_inputs(root, cycle, due - 0.001))), 1)
            self.assertEqual(AnalysisDiagnosticRetention(root, clock=lambda: due - 0.001).expire(), due)
            self.assertTrue((archive / "attachments/android-work/inputs.json").exists())
            self.assertFalse(list(managed_failed_inputs(root, cycle, due)))
            owner = AnalysisDiagnosticRetention(root, clock=lambda: due)
            owner.expire()
            owner.expire()
            self.assertFalse((archive / "attachments").exists())
            self.assertEqual(file_identity(record), before)

    def test_symlinked_analysis_cannot_archive_or_expire_sibling_data(self):
        """Both operations reject the intermediate analysis link before mutation."""
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary).resolve()
            runtime = base / "runtime"
            runtime.mkdir()
            outside = base / "sibling"
            outside.mkdir()
            cycle = str(uuid.uuid4())
            staged = workspace(outside, cycle, uuid.uuid4().hex)
            attachments = staged / "attachments"
            attachments.mkdir(parents=True)
            (attachments / "marker").touch()
            finish_attempt(staged, stage="analysis", code="failed", message="fixture")
            archive = outside / ".failed" / staged.name
            staged = workspace(outside, cycle, uuid.uuid4().hex)
            (staged / "attachments").mkdir(parents=True)
            (staged / "attachments/marker").touch()
            target = runtime / "analysis"
            target.symlink_to(outside, target_is_directory=True)

            with self.assertRaises(RuntimeConfigurationError):
                RuntimePaths.from_root(runtime).prepare_directories()
            with self.assertRaises(OSError):
                recover_stopped_attempts(target)
            with self.assertRaises(OSError):
                AnalysisDiagnosticRetention(target, clock=lambda: 4_000_000_000).expire()
            self.assertTrue((staged / "attachments/marker").is_file())
            self.assertTrue((archive / "attachments/marker").is_file())

    def test_parent_retries_after_failure_record_fsync_from_online_maintenance(self):
        """Retry only a confirmed stopped worker and retain its first failure time."""
        fixture = independent.AndroidIndependentCleanupTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        root = fixture.paths.analysis_dir
        failed_cycle = str(uuid.uuid4())
        original_time = 1_800_000_000
        program = """
import os, sys
from pathlib import Path
from ioscoverage.lifecycle.analysis_diagnostics import ATTEMPT_ENV, workspace
staging = workspace(Path(sys.argv[1]), sys.argv[2], os.environ[ATTEMPT_ENV])
(staging / 'attachments').mkdir(parents=True)
(staging / 'attachments/marker').write_text('worker diagnostic')
os._exit(7)
"""
        now = [original_time]
        retention = AnalysisDiagnosticRetention(root, clock=lambda: now[0])
        original_fsync = os.fsync
        faults = []

        def fail_first_record_sync(fd):
            if stat.S_ISREG(os.fstat(fd).st_mode) and not faults:
                faults.append("failure record fsync")
                raise OSError(errno.ENOSPC, "fixture out of space")
            return original_fsync(fd)

        with RuntimeProcessLock(fixture.paths.server_lock) as lease:
            orchestrator = ProcessCycleAnalysisOrchestrator(
                fixture.paths.root, {}, root,
                command_factory=lambda cycle: (sys.executable, "-c", program, str(root), cycle),
                runtime_lock_descriptor=lease.lease_descriptor,
                diagnostic_finisher=retention.finish_attempt,
            )
            with patch("ioscoverage.lifecycle.analysis_diagnostics.os.fsync", side_effect=fail_first_record_sync):
                with self.assertRaises(CycleAnalysisOrchestrationError):
                    orchestrator.analyze(failed_cycle)
            self.assertEqual(faults, ["failure record fsync"])
            self.assertFalse(orchestrator.has_active_process_group())
            staged, = (root / ".staging").iterdir()
            self.assertFalse((staged / "failure.json").exists())

            unknown = workspace(root, str(uuid.uuid4()), uuid.uuid4().hex)
            (unknown / "attachments").mkdir(parents=True)
            (unknown / "attachments/marker").write_text("unproven ownership")
            now[0] += 60
            retention.maintain()
            retention.maintain()
            self.assertFalse(staged.exists())
            self.assertFalse((unknown / "failure.json").exists())
            self.assertFalse(fixture.cleaner.run()["candidates"])
            (unknown / "attachments/marker").unlink()
            (unknown / "attachments").rmdir()
            unknown.rmdir()
            self.assertEqual(len(fixture.cleaner.run()["candidates"]), 1)
            archive = root / ".failed" / staged.name
            recorded = json.loads((archive / "failure.json").read_bytes())
            self.assertEqual(recorded["cycle_id"], failed_cycle)
            self.assertEqual(datetime.fromisoformat(recorded["failed_at"]).timestamp(), original_time)
            self.assertEqual((archive / "attachments/marker").read_text(), "worker diagnostic")

    def test_diagnostic_hold_is_limited_to_its_cycle_and_due_time(self):
        """A07 can still delete an unrelated proved duplicate while diagnostics are readable."""
        fixture = independent.AndroidIndependentCleanupTests()
        fixture.independent_format = FORMAT
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        publisher = formal.AndroidFormalRawReferenceTests()
        publisher.f = fixture
        publisher.store = CoverageReportStore(fixture.paths.analysis_dir, None)
        published, inputs = publisher.formal(fixture.old)
        # Only the failed copy will depend on the old result during this test.
        shutil.rmtree(published)
        shutil.rmtree(fixture.paths.analysis_dir / "cycle-latest" / fixture.cycle / published.name)
        root = fixture.paths.analysis_dir

        unrelated = workspace(root, str(uuid.uuid4()), uuid.uuid4().hex)
        artifacts = unrelated / "attachments/android-work"
        artifacts.mkdir(parents=True)
        (artifacts / "partial").write_bytes(b"diagnostic")
        self.assertFalse(fixture.cleaner.run()["candidates"])
        with patch("ioscoverage.lifecycle.analysis_diagnostics.os.rename", side_effect=OSError("transient")):
            with self.assertRaises(OSError):
                finish_attempt(unrelated, stage="analysis", code="failed", message="fixture")
        record = (unrelated / "failure.json").read_bytes()
        self.assertEqual(len(fixture.cleaner.run()["candidates"]), 1)
        with RuntimeProcessLock(fixture.paths.server_lock):
            recover_stopped_attempts(root, recorded_only=True)
        self.assertEqual((root / ".failed" / unrelated.name / "failure.json").read_bytes(), record)
        self.assertFalse(unrelated.exists())

        own = workspace(root, fixture.cycle, uuid.uuid4().hex)
        attached = own / "attachments/android-work"
        attached.mkdir(parents=True)
        write(attached / "inputs.json", inputs)
        with patch("ioscoverage.lifecycle.analysis_diagnostics.os.rename", side_effect=OSError("transient")):
            with self.assertRaises(OSError):
                finish_attempt(own, stage="analysis", code="failed", message="fixture")
        pending_record = own / "failure.json"
        due = datetime.fromisoformat(json.loads(pending_record.read_bytes())["failed_at"]).timestamp() + RETENTION_SECONDS
        with patch("ioscoverage.lifecycle.android_independent_cleanup.time.time", return_value=due - 0.1):
            plan = fixture.cleaner.run()
            self.assertFalse(plan["candidates"])
            self.assertIn("failed_attempt_current_raw", next(
                item["reasons"] for item in plan["retained"]
                if item["reference"]["input_set_sha256"] == fixture.old.name))
        with patch("ioscoverage.lifecycle.android_independent_cleanup.time.time", return_value=due):
            plan = fixture.cleaner.run()
            self.assertEqual(len(plan["candidates"]), 1)
            fixture.cleaner.run(True, plan)
        self.assertFalse(fixture.old.exists())
        self.assertTrue(fixture.new.exists())
        self.assertTrue(pending_record.exists())
