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

    def test_import_only_selected_parameters_and_handle_name_collision(self):
        from nss_app.ui.workbench import QFileDialog
        w = self.w
        source = w.path
        w.project.workspace["presets"] = {"stone": dict(style="B", size=[1800,1200])}
        assert w.persist()
        w.new()
        w.path = source.with_name("other.nssproj")
        w.project.workspace["presets"] = {"stone": dict(style="D", size=[1800,1200])}
        d = PresetLibrary(w)
        with patch.object(QFileDialog,"getOpenFileName",return_value=(str(source),"")), patch.object(
                QInputDialog,"getItem",return_value=("stone",True)):
            d.import_project()
            d.import_project()
        self.assertEqual(set(d.presets()), {"stone","stone (2)"})
        self.assertEqual(d.presets()["stone"]["style"],"D")
        self.assertEqual(d.presets()["stone (2)"]["style"],"B")
        self.assertFalse(w.raw)
        self.assertEqual(w.settings()["all"]["style"],"A")
        d.use.click()
        self.assertEqual(w.settings()["all"]["style"],"B")

    def test_restore_preserves_independent_regions_and_future_versions(self):
        import json
        from ._bootstrap import REPO_ROOT
        w = self.w
        data = [json.loads((REPO_ROOT/f"development/records/UI-02/A43/{i}/layout.json").read_bytes())
                for i in (1,2)]
        w.accept_layout(data)
        original = w.history.currentData()
        common = w.apply_config(data[0]["request"])
        w.record_scope(w.project.workspace,original,{"all":common,"1":common})
        w.accept_layout(data)
        previous = w.history.currentData()
        seed = w.project.workspace["next_seed"]
        w.history.setCurrentIndex(1)
        w.rollback.click()
        self.assertEqual(w.settings()["1"],common)
        self.assertEqual(w.compare.currentData(),previous)
        self.assertEqual(w.history.count(),4)
        self.assertEqual(w.project.workspace["next_seed"],seed)
        self.assertEqual(w.assets[original],w.assets[w.history.currentData()])
        self.assertFalse(w.rollback.isEnabled())
        w.restore(w.commands.undo)
        self.assertEqual(w.history.count(),3)
        w.restore(w.commands.redo)
        self.assertEqual(w.history.count(),4)
