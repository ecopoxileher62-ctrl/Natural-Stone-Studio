from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from ._bootstrap import REPO_ROOT

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PySide6.QtWidgets import QApplication

    from nss_app.ui.main_window import MainWindow
except ImportError as exc:  # pragma: no cover
    raise unittest.SkipTest(f"PySide6 unavailable: {exc}") from exc

RUN = REPO_ROOT / "development/records/G3-83/trial/NSS-run-db65f1ef290a"


class A5PageTests(unittest.TestCase):
    """The A5 pages read the result of the last real generation."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyle("Fusion")

    def _window_with_result(self):
        window = MainWindow()
        window.create_project("A5 自测项目", "mm")
        manifest = json.loads((RUN / "result" / "batch-manifest.json")
                              .read_text(encoding="utf8"))
        window.generation.result = {"manifest": manifest, "directory": str(RUN)}
        window.generation.binding = window.generation._project_key()
        window.refresh_all()
        return window

    def test_the_numbering_page_lists_every_stone(self) -> None:
        window = self._window_with_result()
        try:
            page = window.pages_list[7][1]
            self.assertEqual(page.table.rowCount(), len(page.index))
            self.assertEqual(len(page.records), 52)
            self.assertEqual(len({record["number"] for record in page.records}), 52)
            self.assertIn("52 块石材", page.summary.text())
        finally:
            window.close()

    def test_the_statistics_page_adds_up(self) -> None:
        window = self._window_with_result()
        try:
            page = window.pages_list[8][1]
            self.assertEqual(page.stats["stones"], 52)
            self.assertEqual(page.stats["shapes"], len(page.index))
            self.assertAlmostEqual(page.stats["total_area_mm2"], 12_000_000.0, places=3)
            self.assertGreater(page.table.rowCount(), 0)
        finally:
            window.close()

    def test_the_exports_write_files(self) -> None:
        window = self._window_with_result()
        try:
            detail = window.pages_list[7][1]
            stats = window.pages_list[8][1]
            with tempfile.TemporaryDirectory() as folder:
                sheet = Path(folder) / "detail.dxf"
                from nss_app.services import fabrication
                fabrication.write_detail_sheet(detail.index, sheet)
                self.assertTrue(sheet.is_file())
                index_csv = fabrication.write_number_index(detail.records, detail.index,
                                                            Path(folder) / "index.csv")
                self.assertTrue(index_csv.is_file())
                stats_csv = fabrication.write_statistics_csv(stats.stats,
                                                             Path(folder) / "stats.csv")
                self.assertTrue(stats_csv.is_file())
                plan = fabrication.write_construction_dxf(stats.regions,
                                                          Path(folder) / "plan.dxf")
                self.assertEqual(plan["faces"], 52)
        finally:
            window.close()

    def test_a_project_without_a_result_says_so(self) -> None:
        window = MainWindow()
        try:
            window.create_project("空项目", "mm")
            window.refresh_all()
            page = window.pages_list[7][1]
            self.assertEqual(page.table.rowCount(), 0)
            self.assertFalse(page.detail_button.isEnabled())
            self.assertIn("尚未生成", page.summary.text())
        finally:
            window.close()


if __name__ == "__main__":
    unittest.main()
