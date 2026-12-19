"""The default stock size is 1500x1000 mm and a manual change always wins."""
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
from . import _bootstrap
from nss_app.ui.workbench import Workbench


class DefaultStockSizeTests(unittest.TestCase):
    def setUp(self):
        self.app = QApplication.instance() or QApplication([])
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.window = Workbench()
        self.window.root = Path(folder.name)
        self.addCleanup(self.window.close)

    def test_a_fresh_project_uses_the_registered_default_stock_size(self):
        self.assertEqual([s.value() for s in self.window.sizes], [1500, 1000])

    def test_a_manual_stock_size_is_kept_and_written_back(self):
        window = self.window
        window.sizes[0].setValue(1800)
        window.sizes[1].setValue(1200)
        window.edit()
        window.sync()
        self.assertEqual([s.value() for s in window.sizes], [1800, 1200])
        saved = window.settings()["all"]["size"]
        self.assertEqual(list(saved), [1800, 1200])

    def test_the_default_does_not_overwrite_a_saved_manual_size(self):
        window = self.window
        window.sizes[0].setValue(2400)
        window.sizes[1].setValue(900)
        window.edit()
        window.project.workspace["settings"] = {
            "all": {"style": "A", "size": [2400, 900], "layout": "reference"}
        }
        window.sync()
        self.assertEqual([s.value() for s in window.sizes], [2400, 900])


if __name__ == "__main__":
    unittest.main()
