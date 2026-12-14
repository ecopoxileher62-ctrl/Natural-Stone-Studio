"""Fixed regression for the large-sample runner and the construction DXF.

The large sample is the formal scale check of the accepted five-style
engine. These tests run the real runner on a fixed field and then audit the
construction DXF it writes, so a regression in either the layout or the
contractual export is caught.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class LargeSampleTests(unittest.TestCase):
    """Large field generation and the construction DXF it produces."""

    # side_mm, seed, style
    CASES = [
        (12000, 1022, "A"),
    ]

    def _run(self, side, seed, style):
        out = Path(tempfile.mkdtemp(prefix="nss-large-"))
        try:
            result = subprocess.run(
                [sys.executable, str(HERE / "large_sample.py"), style,
                 str(seed), str(side), str(out / "case"), "--budget", "300"],
                capture_output=True, text=True, timeout=600)
            if result.returncode != 0 and not (out / "case" / "report.json").exists():
                self.fail("large sample failed:\n" + result.stderr[-2000:])
            report = json.loads((out / "case" / "report.json").read_bytes())
            return report, out / "case"
        except BaseException:
            shutil.rmtree(out, ignore_errors=True)
            raise

    def test_large_sample_passes_every_gate(self):
        for side, seed, style in self.CASES:
            with self.subTest(side=side, seed=seed):
                report, folder = self._run(side, seed, style)
                try:
                    self.assertTrue(report["local_pass"],
                                    str(report.get("failures"))[:400])
                    self.assertEqual(report["failures"], {})
                    self.assertEqual(report["net_blocked"], 0)
                    self.assertTrue(report["after"]["ok"])
                    self.assertEqual(len(report["after"]["four"]), 0)
                    self.assertEqual(len(report["after"]["near"]), 0)
                    self.assertEqual(len(report["after"]["intersections"]), 0)
                    stone_count = (report["stones"] if isinstance(report["stones"], int)
                                   else len(report["stones"]))
                    self.assertEqual(report["faces"], stone_count)
                    self.assertLess(report["unclosed"], 1e-6)
                    self.assertLess(report["delta_mm2"], 1e-5)
                    self.assertLess(abs(report["duplicate_mm"]), 1e-5)
                finally:
                    shutil.rmtree(folder.parent, ignore_errors=True)

    def test_construction_dxf_follows_the_contract(self):
        from audit_construction_dxf import audit
        for side, seed, style in self.CASES:
            with self.subTest(side=side, seed=seed):
                report, folder = self._run(side, seed, style)
                try:
                    dxf = folder / "construction.dxf"
                    self.assertTrue(dxf.exists(), "construction DXF missing")
                    result = audit(dxf, report["width_mm"], report["height_mm"])
                    self.assertTrue(result["pass"], json.dumps(result)[:600])
                    stone_count = (report["stones"] if isinstance(report["stones"], int)
                                   else len(report["stones"]))
                    self.assertEqual(result["label_count"], stone_count)
                    self.assertTrue(result["labels_unique"])
                    self.assertEqual(result["duplicated_seams"], 0)
                    self.assertTrue(result["boundary_closed"])
                    self.assertTrue(result["seam_all_open"])
                finally:
                    shutil.rmtree(folder.parent, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
