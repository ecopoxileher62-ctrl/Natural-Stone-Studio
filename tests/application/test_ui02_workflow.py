"""Offline interaction tests. Only existing recorded layouts are used."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication, QFileDialog
from ._bootstrap import REPO_ROOT
from nss_app.ui.workbench import Workbench


class WorkspaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.window = Workbench()
        self.window.root = self.root
        self.addCleanup(self.window.close)

    def test_older_package_opens_as_separate_design(self):
        file = REPO_ROOT / "development/records/G3-83/trial/trial-project.nssproj"
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(file), "")):
            self.window.open_file()
        self.assertEqual(len(self.window.boundaries), 2, self.window.status.text())
        self.assertIsNone(self.window.path)
        self.assertTrue(self.window.persist())
        self.assertTrue(self.window.path.is_relative_to(self.root))

    def test_region_override_and_preset(self):
        w = self.window
        w.import_path(REPO_ROOT / "application/fixtures/two_small_regions.dxf")
        w.sizes[0].setValue(1150)
        w.sizes[1].setValue(540)
        w.region.setCurrentIndex(2)
        w.cards["D"].click()
        self.assertEqual(w.settings()["all"]["style"], "A")
        self.assertEqual(w.settings()["2"]["style"], "D")
        preset = str(self.root / "choice.json")
        with patch.object(QFileDialog, "getSaveFileName", return_value=(preset, "")):
            w.save_preset()
        w.region.setCurrentIndex(0)
        w.sizes[0].setValue(920)
        with patch.object(QFileDialog, "getOpenFileName", return_value=(preset, "")):
            w.load_preset()
        self.assertEqual(w.settings()["all"]["size"], [1150, 540])
        self.assertEqual(w.settings()["all"]["style"], "D")
        self.assertTrue(w.flush())
        self.assertTrue(w.path.exists())
