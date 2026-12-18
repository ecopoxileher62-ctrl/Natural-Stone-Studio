"""Export stays available when the plan has unresolved shared seams.

User request 2026-12-18: the DXF export button used to stay locked whenever
the generated paving did not meet every quality rule. The lock is removed;
the quality problem is reported and the operator decides. Structural damage
still stops the export because such a file would be wrong, not imperfect.
"""
from __future__ import annotations

import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from ._bootstrap import REPO_ROOT

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import ezdxf

from nss_app.services import planar

RUNS = REPO_ROOT / "development" / "records" / "UI-02"
SOURCE = (REPO_ROOT / "application/fixtures/two_small_regions.dxf").read_bytes()


def layouts(run: str):
    return [json.loads((RUNS / run / str(index) / "layout.json").read_bytes())
            for index in (1, 2)]


class ExportUnlockTests(unittest.TestCase):
    def setUp(self):
        self.folder = TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.target = Path(self.folder.name) / "plan.dxf"

    def test_deviated_plan_still_exports_and_reports(self):
        plan = layouts("test1")
        self.assertEqual(sum(len(item["deviations"]) for item in plan), 2)
        report = planar.export_plan(SOURCE, plan, self.target)
        self.assertTrue(self.target.exists())
        self.assertEqual(report["deviations"], 2)
        self.assertTrue(report["warnings"], "the operator must be told what is wrong")
        document = ezdxf.readfile(self.target)
        self.assertEqual(document.units, 4)
        self.assertEqual(len(document.modelspace().query("TEXT")), report["faces"])
        self.assertEqual(report["faces"], sum(len(item["faces"]) for item in plan))

    def test_clean_plan_exports_without_warnings(self):
        report = planar.export_plan(SOURCE, layouts("A43"), self.target)
        self.assertEqual(report["deviations"], 0)
        self.assertEqual(report["warnings"], [])
        self.assertEqual(report["faces"], 76)

    def test_empty_plan_is_refused(self):
        with self.assertRaises(ValueError):
            planar.export_plan(SOURCE, [], self.target)
        self.assertFalse(self.target.exists())

    def test_broken_geometry_is_still_refused(self):
        plan = layouts("A43")
        plan[0]["seams"].append(plan[0]["seams"][0])
        self.target.write_bytes(b"previous")
        with self.assertRaises(ValueError):
            planar.export_plan(SOURCE, plan, self.target)
        self.assertEqual(self.target.read_bytes(), b"previous")


class ExportButtonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_button_stays_enabled_with_deviations(self):
        try:
            from nss_app.ui.workbench import Workbench
        except ImportError as exc:  # pragma: no cover
            raise unittest.SkipTest(f"PySide6 unavailable: {exc}") from exc
        window = Workbench()
        try:
            plan = layouts("test1")
            window.assets = {"v1": json.dumps(plan).encode()}
            window.loading = False
            window.history.addItem("版本 1", "v1")
            window.history.setCurrentIndex(window.history.count() - 1)
            self.assertTrue(window.export.isEnabled(), "the export button must not be locked")
            self.assertIn("可导出", window.result.text())
            self.assertIn("分缝偏差 2", window.result.text())
        finally:
            window.close()


if __name__ == "__main__":
    unittest.main()
