"""Closed DXF with redundant end vertex and omitted insertion units."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication, QFileDialog
from . import _bootstrap
from nss_app.ui.workbench import Workbench


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.app = QApplication.instance() or QApplication([])
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.window = Workbench()
        self.window.root = self.root
        self.addCleanup(self.window.close)

    def test_unitless_closed_loop_and_repeated_endpoint(self):
        import ezdxf
        from PySide6.QtWidgets import QMessageBox
        doc = ezdxf.new("R2010", units=0)
        doc.modelspace().add_lwpolyline(
            [(0, 0, 0), (3000, 0, .1), (3000, 2000, 0), (0, 2000, 0), (0, 0, 0)],
            format="xyb", close=True)
        path = self.root / "closed.dxf"
        doc.saveas(path)
        w = self.window
        with patch.object(QMessageBox, "question", return_value=QMessageBox.No):
            w.import_path(path)
            self.assertIsNone(w.raw)
        with patch.object(QMessageBox, "question", return_value=QMessageBox.Yes) as prompt:
            w.import_path(path)
            self.assertEqual(len(w.boundaries), 1, w.status.text())
            self.assertEqual(w.assets[w.project.workspace["cad"]], path.read_bytes())
            self.assertTrue(w.persist())
            with patch.object(QFileDialog, "getOpenFileName", return_value=(str(w.path), "")):
                w.open_file()
            self.assertEqual(prompt.call_count, 1)
            self.assertEqual(len(w.boundaries), 1)
