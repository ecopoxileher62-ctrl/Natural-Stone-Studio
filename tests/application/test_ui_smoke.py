from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from ._bootstrap import REPO_ROOT

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PySide6.QtWidgets import QApplication

    from nss_app.ui.main_window import MainWindow
    from nss_app.services import project_store
except ImportError as exc:  # pragma: no cover
    raise unittest.SkipTest(f"PySide6 unavailable: {exc}") from exc

FIXTURE = REPO_ROOT / "tests" / "application" / "fixtures" / "sample_two_regions.dxf"


class DesktopWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyle("Fusion")

    def test_full_a1_a2_workflow_offscreen(self) -> None:
        window = MainWindow()
        try:
            self.assertIsNone(window.project)
            window.create_project("界面自测项目", "mm")
            window.nav.setCurrentRow(1)
            self.assertTrue(window.cad._parse_and_import_for_smoke(FIXTURE, "mm"))
            self.assertEqual(len(window.project.regions), 2)
            self.assertGreaterEqual(len(window.project.boundaries), 2)

            window.nav.setCurrentRow(2)
            window.style._add_builtin_for_smoke("A")
            self.assertEqual(len(window.project.style_entries), 1)

            window.nav.setCurrentRow(3)
            window.stock._add_stock_for_smoke(
                {
                    "vendor": "自测厂家（非默认规格）", "code": "T-STOCK-01",
                    "raw_l_mm": 1800, "raw_w_mm": 1200, "raw_h_mm": 300,
                    "usable_l_mm": 1750, "usable_w_mm": 1150, "usable_h_mm": 280,
                    "finished_thickness_mm": 30, "kerf_mm": 3, "allowance_mm": 20, "quantity": 8,
                }
            )
            window._assign_smoke()
            for region in window.project.regions:
                state, problems = window.project.region_status(region)
                self.assertEqual((state, problems), ("READY", []))

            with tempfile.TemporaryDirectory() as folder:
                target = Path(folder) / "ui_workflow.nssproj"
                window.project_path = target
                project_store.save_project(window.project, target, window.assets)
                project_store.clear_autosave(target)
                reopened, assets, warnings = project_store.open_project(target)
                self.assertEqual(warnings, [])
                self.assertEqual(reopened.name, "界面自测项目")
                self.assertEqual(len(assets), 2)  # original CAD + reference image
                shot = Path(folder) / "cad_page.png"
                window.nav.setCurrentRow(1)
                self.app.processEvents()
                self.assertTrue(window.grab().save(str(shot)))
                self.assertGreater(shot.stat().st_size, 1000)

            window.undo()
            self.assertEqual(len(window.project.stock_specs), 1, "undo only rolls back the last command")
            window.redo()
            self.assertEqual(len(window.project.stock_specs), 1)
            self.assertIn("NOT VERIFIED", window.engine_label.text())
        finally:
            window.close()


if __name__ == "__main__":
    unittest.main()
