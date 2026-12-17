"""Replay the bounded #75 repair on existing layouts, never regenerate."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

from shared_seam_runtime import RECORDS, audit_written

ARCHIVE = RECORDS / "G3-WORKBUDDY/G2-27-MULTI-OUTER-DIAGNOSTIC-20261217"


class SharedSeamTests(unittest.TestCase):
    def test_old_combined_drawing_has_eight_long_runs(self):
        result = audit_written(ARCHIVE / "batch/combined-network.dxf", "A", 145)
        self.assertFalse(result["passed"])
        self.assertEqual(result["failures"], {"LONG_STRAIGHT_RUN": 8})

    def test_two_archived_regions_keep_walls_and_shared_ownership(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [sys.executable, str(RECORDS / "G3-AUDIT/replay_seams.py"), tmp],
                capture_output=True, text=True, timeout=120,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            for index, (faces, seams, repairs) in enumerate(((38, 90, 3), (26, 55, 5)), 1):
                folder = Path(tmp) / f"region-{index:03}"
                report = json.loads((folder / "readback.json").read_bytes())
                self.assertTrue(report["mapping"]["native_unchanged"])
                self.assertEqual(report["cad"]["cad_faces"], faces)
                self.assertEqual(report["cad"]["cad_fragments"], 0)
                self.assertEqual(report["cad"]["cad_delta_mm2"], 0)
                self.assertTrue(report["check"]["local_pass"])
                self.assertEqual(report["curvature"]["measured"], seams)
                self.assertTrue(report["curvature"]["passed"])
                self.assertEqual(len(report["changes"]), repairs)
                self.assertTrue(all(len(set(c["owners"])) == 2 for c in report["changes"]))
                self.assertFalse(audit_written(folder / "network.dxf", "A", seams + 1)["passed"])
