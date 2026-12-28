from unittest.mock import patch
import unittest
from . import test_region_manager
from nss_app.ui.workbench import PresetLibrary, QInputDialog, QMessageBox


class LibraryTests(unittest.TestCase):
    setUpClass = classmethod(test_region_manager.Regions.setUpClass.__func__)
    setUp = test_region_manager.Regions.setUp

    def test_whole_drawing_restores_empty_overrides(self):
        w = self.w
        d = PresetLibrary(w)
        with patch.object(QInputDialog, "getText", return_value=("base", True)):
            d.save(False)
        w.pick_region(2)
        w.cards["B"].click()
        self.assertIn("2", w.settings())
        d.activate()
        self.assertIn("2", w.settings())
        w.pick_region(0)
        d.activate()
        self.assertEqual(set(w.settings()), {"all"})
        w.restore(w.commands.undo)
        self.assertEqual(w.settings()["2"]["style"], "B")

    def test_rename_remove_undo(self):
        w = self.w
        d = PresetLibrary(w)
        with patch.object(QInputDialog, "getText", side_effect=[("one",True),("two",True)]):
            d.save(False)
            d.save(True)
        self.assertEqual(list(d.presets()), ["two"])
        with patch.object(QMessageBox, "question", return_value=QMessageBox.Yes):
            d.delete()
        self.assertFalse(d.presets())
        w.restore(w.commands.undo)
        self.assertIn("two", d.presets())

    def test_reject_wrong_source_or_unknown_format(self):
        w = self.w
        data = w.snapshot_preset(full=True)
        before = w.settings()
        for bad in [data | {"cad": "wrong"},data | {"format": "regions-v20"}]:
            with self.assertRaises(ValueError):
                w.install_preset(bad)
            self.assertEqual(w.settings(), before)
