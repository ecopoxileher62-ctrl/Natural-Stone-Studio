"""Project migration, diagnostics and safe CAD switching."""
from copy import deepcopy
import unittest
from . import test_region_manager
from ._bootstrap import REPO_ROOT
from nss_app.services import transfer, planar, project_store
from nss_app.ui.workbench import QFileDialog
from unittest.mock import patch


class Migration(unittest.TestCase):
    setUpClass = classmethod(test_region_manager.Regions.setUpClass.__func__)

    def setUp(self):
        test_region_manager.Regions.setUp(self)
        self.w.root = self.w.path.parent / "recent"

    def test_original_not_replaced(self):
        w = self.w
        self.assertTrue(w.persist())
        before = w.path.read_bytes()
        with self.assertRaises(ValueError):
            transfer.write_copy(w.project,w.assets,w.path,w.path,w.styles)
        self.assertEqual(before,w.path.read_bytes())

    def test_external_reference_not_silently_dropped(self):
        w = self.w
        dest = w.path.with_name("other.nssproj")
        dest.write_bytes(b"original")
        w.project.workspace["presets"] = {"bad":dict(style="A",size=[1800,1200],custom_sha="not-stored")}
        with self.assertRaisesRegex(ValueError,"自定义原图"):
            transfer.write_copy(w.project,w.assets,dest,w.path,w.styles)
        self.assertEqual(dest.read_bytes(),b"original")

    def test_unlinked_history_rejected(self):
        w = self.w
        broken = deepcopy(w.project)
        broken.workspace.update(active_version="missing")
        dest = w.path.with_name("broken.nssproj")
        project_store.save_project(broken,dest,w.assets)
        self.assertFalse(w.open_path(dest))
        self.assertNotIn("missing",w.project.workspace.values())
        self.assertEqual(len(w.boundaries),2)

    def test_replace_drawing_keeps_previous_project(self):
        w = self.w
        old = w.project.project_id
        w.cards["C"].click()
        path = w.path
        source = REPO_ROOT/"application/fixtures"
        w.import_path(source/"two_small_regions.dxf")
        self.assertEqual(w.project.project_id,old)
        w.import_path(source/"open_ring.dxf")
        self.assertEqual(w.project.project_id,old)
        w.import_path(source/"single_region_with_hole.dxf")
        self.assertNotEqual(w.project.project_id,old)
        self.assertIsNone(w.path)
        self.assertEqual(w.settings()["all"]["style"],"C")
        self.assertEqual(project_store.open_project(path)[0].project_id,old)
        self.assertIn(path.resolve(),w.recent_paths())

    def test_branch_and_invalid_ring_diagnostics(self):
        from .test_contours import drawing,split_rectangle
        def branched(m):
            split_rectangle(m)
            m.add_line((0,0),(-12,45),dxfattribs={"layer":"guide"})
        with self.assertRaises(ValueError) as ex:
            planar.inspect(drawing(branched))
        message = str(ex.exception)
        for text in ["分叉","guide","X=-12","Y=45","#"]:
            self.assertIn(text,message)
        with self.assertRaisesRegex(ValueError,"1500 1500"):
            planar.inspect(drawing(lambda m:m.add_lwpolyline([(0,0),(3000,3000),(3000,0),(0,3000)],close=True)))
