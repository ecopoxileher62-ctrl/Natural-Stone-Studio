from pathlib import Path
from unittest.mock import patch
import json
from copy import deepcopy
from . import test_region_manager
import unittest
from nss_app.ui.workbench import QFileDialog
from nss_app.services import planar


class Controls(unittest.TestCase):
    setUpClass = classmethod(test_region_manager.Regions.setUpClass.__func__)
    setUp = test_region_manager.Regions.setUp

    def choose(self, box, value):
        box.setCurrentIndex(box.findData(value))
        self.assertEqual(box.currentData(), value)

    def test_endpoint_and_mode_link(self):
        w = self.w
        self.choose(w.joint, "equal")
        w.widths[0].setValue(8)
        self.choose(w.joint, "variable")
        self.assertGreater(w.widths[1].value(), 8)
        w.widths[1].setValue(2)
        self.assertLess(w.widths[0].value(), 2)
        self.choose(w.joint, "tight")
        self.assertEqual(planar.design_controls(w.settings()["all"])["joint_max_mm"], 0)

    def test_portable_multiregion(self):
        w = self.w
        image, digest = planar.references()["A"]
        folder = w.path.parent
        target = folder / "settings.json"
        w.pick_region(1)
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(image), "")):
            w.custom()
        self.choose(w.stone_scale, "large")
        self.choose(w.fidelity, "close")
        self.choose(w.placement, "mixed")
        self.choose(w.area_mix, "more_small")
        self.choose(w.joint, "variable")
        w.pick_region(0)
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(target), "")):
            w.save_preset()
        data = json.loads(target.read_bytes())
        self.assertIn(digest, data["references"])
        w.new()
        w.path = folder / "other.nssproj"
        from ._bootstrap import REPO_ROOT
        w.import_path(REPO_ROOT / "application/fixtures/two_small_regions.dxf")
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(target), "")):
            w.load_preset()
            self.assertEqual(w.settings(), data["settings"])
            w.pick_region(1)
            self.assertEqual(w.library.currentData(), digest)
            self.assertEqual(w.fidelity.currentData(), "close")
            w.pick_region(0)
            w.restore(w.commands.undo)
            self.assertLess(w.library.findData(digest), 0)
            before = deepcopy(w.settings())
            data["references"][digest]["image"] = "YQ=="
            target.write_text(json.dumps(data))
            w.load_preset()
            self.assertEqual(before, w.settings())
            self.assertLess(w.library.findData(digest), 0)

    def test_only_joints(self):
        from ._bootstrap import REPO_ROOT
        item = json.loads((REPO_ROOT/"development/records/UI-02/A43/1/layout.json").read_bytes())
        old = deepcopy(item)
        settings = dict(item["request"], joint_mode="equal", joint_mm=3, joint_max_mm=3)
        changed = planar.reapply_joints(item, settings)
        self.assertEqual(item, old)
        self.assertEqual(set(changed["joint_widths_mm"]), {3})
        self.assertEqual(changed["seams"], old["seams"])
        for key, value in dict(stone_scale="large", area_mix="more_small", placement="mixed",
                               fidelity="close", style="B", size=[900,600]).items():
            with self.assertRaises(ValueError):
                planar.reapply_joints(item, settings | {key:value})
