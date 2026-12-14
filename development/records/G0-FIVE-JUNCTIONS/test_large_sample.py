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

    # side_mm, seed, style. Seeded recovery is recorded in every report.
    CASES = [
        (12000, 1022, "A"),
        (12000, 7, "A"),
        (12000, 999, "A"),
    ]
    _cache = {}
    _tempdirs = []

    @classmethod
    def tearDownClass(cls):
        for path in cls._tempdirs:
            shutil.rmtree(path, ignore_errors=True)

    def _run(self, side, seed, style):
        key = (side, seed, style)
        if key in self._cache:
            return self._cache[key]
        out = Path(tempfile.mkdtemp(prefix="nss-large-"))
        self._tempdirs.append(out)
        result = subprocess.run(
            [sys.executable, str(HERE / "large_sample.py"), style,
             str(seed), str(side), str(out / "case"), "--budget", "300"],
            capture_output=True, text=True, timeout=1800)
        if result.returncode != 0 and not (out / "case" / "report.json").exists():
            self.fail("large sample failed:\n" + result.stderr[-2000:])
        report = json.loads((out / "case" / "report.json").read_bytes())
        self._cache[key] = (report, out / "case")
        return self._cache[key]

    def test_large_sample_passes_every_gate(self):
        for side, seed, style in self.CASES:
            with self.subTest(side=side, seed=seed):
                report, _ = self._run(side, seed, style)
                self.assertTrue(report["local_pass"],
                                str(report.get("failures"))[:400])
                self.assertEqual(report["failures"], {})
                self.assertEqual(report["net_blocked"], 0)
                self.assertTrue(report["after"]["ok"])
                self.assertEqual(len(report["after"]["four"]), 0)
                self.assertEqual(len(report["after"]["near"]), 0)
                self.assertEqual(len(report["after"]["intersections"]), 0)
                self.assertEqual(report["requested_seed"], seed)
                self.assertTrue(report["seed_attempts"])
                self.assertTrue(any(a["pass"] for a in report["seed_attempts"]))
                stone_count = (report["stones"] if isinstance(report["stones"], int)
                               else len(report["stones"]))
                self.assertEqual(report["faces"], stone_count)
                self.assertLess(report["unclosed"], 1e-6)
                self.assertLess(report["delta_mm2"], 1e-5)
                self.assertLess(abs(report["duplicate_mm"]), 1e-5)

    def test_construction_dxf_follows_the_contract(self):
        from audit_construction_dxf import audit
        for side, seed, style in self.CASES:
            with self.subTest(side=side, seed=seed):
                report, folder = self._run(side, seed, style)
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


if __name__ == "__main__":
    unittest.main()
