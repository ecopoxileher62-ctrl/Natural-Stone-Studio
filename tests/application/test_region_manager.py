import os
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest
from ._bootstrap import REPO_ROOT

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
from nss_app.ui.workbench import Workbench, RegionManager
from nss_app.services import planar


class Regions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.w = Workbench()
        self.w.path = Path(temp.name) / "test.nssproj"
        self.addCleanup(self.w.close)
        self.w.import_path(REPO_ROOT / "application/fixtures/two_small_regions.dxf")

    def test_independent_settings_and_reset(self):
        w = self.w
        d = RegionManager(w)
        self.assertEqual(d.selected(), (1, 2))
        d.select(())
        self.assertFalse(d.run.isEnabled())
        d.select((2,))
        d.apply.click()
        old = w.settings()["2"]["size"][:]
        w.sizes[0].setValue(1900)
        w.edit()
        self.assertEqual(w.settings()["2"]["size"], old)
        d.reset.click()
        self.assertNotIn("2", w.settings())
        d.locate(1, 0)
        self.assertEqual(w.region.currentIndex(), 2)
        self.assertEqual(w.sizes[0].value(), 1900)

    def test_preflight_preserves_invalid_selection(self):
        w=self.w
        settings=w.settings()
        settings["2"]=dict(settings["all"],size=[0,1200])
        failures={}
        previous=[{"request":{"region":i}} for i in (1,2)]
        result=planar.generate(w.raw,settings,w.path.parent/"run",43,lambda _:None,
                               region_id=2,previous=previous,failures=failures)
        self.assertEqual(result,previous)
        self.assertIn("荒料",failures[2])
        self.assertFalse((w.path.parent/"run/2").exists())
        with self.assertRaisesRegex(ValueError,"区域 2"):
            planar.generate(w.raw,settings,w.path.parent/"run",43,lambda _:None,region_id=2)

    def test_irregular_preflight(self):
        root=REPO_ROOT/"development/records/G4-CODEX/G4-84-REGIONS"
        for name,feature in (("concave","凹形"),("strip","狭长"),("holes","2孔")):
            region,=planar.inspect((root/(name+".dxf")).read_bytes())
            check=planar.region_preflight(region,dict(style="A",size=[1200,900]))
            self.assertIn(feature,check["features"])
            self.assertEqual(check["hole_count"], 2 if name=="holes" else 0)
            self.assertGreater(check["area_mm2"],0)

    def test_invalid_changes_isolated_and_unchanged_lock_skipped(self):
        w = self.w
        base = dict(style="A", size=[1800,1200])
        previous = [dict(request=dict(base, region=i)) for i in (1,2)]
        previous[0]["locked_stones"] = [3]
        settings = {"all":base, "2":dict(base, joint_mode="variable", joint_mm=5, joint_max_mm=2)}
        self.assertEqual(planar.changed_regions(settings, previous, [1,2]), (2,))
        errors = {}
        result = planar.generate(w.raw, settings, w.path.parent, 43, lambda _:None,
                                 previous=previous, changed_only=True, failures=errors)
        self.assertEqual(result, previous)
        self.assertEqual(set(errors), {2})
        self.assertIn("缝", errors[2])

    def test_pending_retry_survives_skipped_selection(self):
        from unittest.mock import patch
        w = self.w
        base = dict(style="A", size=[1800,1200])
        w.layouts = [dict(request=dict(base, region=i)) for i in (1,2)]
        w.project.workspace["settings"] = {"all":base,"2":dict(base, style="E")}
        with patch.object(w, "persist", return_value=False):
            w.start(selected=(1,2), changed_only=True)
        self.assertEqual(w.run_ids, {2})
        self.assertEqual(w.project.workspace["pending_batch"]["ids"], [2])

    def test_resume_checks_drawing_membership_parameters_and_contents(self):
        cfg = dict(style="A", size=[1800,1200])
        row = dict(request=dict(cfg, region=1), faces=[{"number":"R1-P01"}])
        batch = dict(ids=[1,2], configs={"1":cfg, "2":cfg}, cad="current",
                     completed={"1":row}, digests={"1":planar.checkpoint_digest(row)})
        planar.validate_batch(batch, "current", 2)
        for cad, count in [("other",2), ("current",1)]:
            with self.assertRaises(ValueError):
                planar.validate_batch(batch, cad, count)
        cfg["style"] = "E"
        with self.assertRaises(ValueError):
            planar.validate_batch(batch, "current", 2)
        cfg["style"] = "A"
        row["faces"].clear()
        with self.assertRaises(ValueError):
            planar.validate_batch(batch, "current", 2)

    def test_checkpoint_belongs_only_to_its_source_version(self):
        w = self.w
        ws = w.project.workspace
        batch = dict(base=None, cad=ws["cad"], ids=[1,2])
        ws["interrupted_batches"] = {"empty":batch}
        self.assertEqual(w.interrupted_batch(), batch)
        batch["base"] = "different"
        self.assertIsNone(w.interrupted_batch())
        batch.update(base=None, cad="other")
        self.assertIsNone(w.interrupted_batch())

    def test_batch_validation_cancel(self):
        w = self.w
        args = (w.raw, w.settings(), w.path.parent, 43, lambda msg: None)
        for ids in [(), (2, 2), (0,), (3,), (True,)]:
            with self.assertRaises(ValueError):
                planar.generate(*args, region_ids=ids)
        with self.assertRaises(InterruptedError):
            planar.generate(*args, region_ids=(1, 2), cancelled=lambda: True)
        self.assertEqual(w.layouts, [])

    def test_named_assignments_and_retry_selection(self):
        w = self.w
        w.project.workspace["presets"] = {
            "shared": dict(style="C",size=[1800,1200]),
            "drawing": w.snapshot_preset(full=True),
        }
        w.project.workspace["pending_batch"] = dict(base=None, ids=[2], changed_only=True)
        d = RegionManager(w)
        self.assertEqual(d.presets.count(), 1)
        self.assertEqual(d.selected(), (2,))
        d.assign.click()
        self.assertEqual(w.settings()["2"]["style"], "C")
        self.assertNotIn("1", w.settings())
        d.select((1,2))
        d.assign.click()
        self.assertIsNot(w.settings()["1"], w.settings()["2"])
        w.project.workspace["pending_batch"]["base"] = "other"
        self.assertEqual(RegionManager(w).selected(), (1,2))
