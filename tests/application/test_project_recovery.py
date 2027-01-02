from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import ezdxf
from . import test_region_manager
from nss_app.ui.workbench import RecentProjects
from nss_app.services import planar,project_store


class Recovery(unittest.TestCase):
    setUpClass = classmethod(test_region_manager.Regions.setUpClass.__func__)

    def setUp(self):
        test_region_manager.Regions.setUp(self)
        self.w.root = self.w.path.parent/"recent"

    def test_edit_snapshot_failure_and_backup(self):
        import json
        from ._bootstrap import REPO_ROOT
        records=REPO_ROOT/"development/records/G4-CODEX"
        w=self.w
        w.import_path(records/"G4-70-BLANK/bridge.dxf")
        layouts=[json.loads((records/"G4-70-BLANK/bridge-43.json").read_bytes())]
        w.accept_layout(layouts)
        self.assertTrue(w.persist())
        source=w.path
        original=source.read_bytes()
        target=Path(str(source)+".edits-case.autosave.nssproj")
        w.edit_checkpoint(target,layouts,"first")
        snapshot=target.read_bytes()
        with patch.object(project_store,"save_project",side_effect=OSError("full")):
            with self.assertRaises(OSError):
                w.edit_checkpoint(target,layouts,"second")
        self.assertEqual(target.read_bytes(),snapshot)
        w.edit_checkpoint(target,layouts,"third")
        backup=Path(str(target)+".bak")
        self.assertEqual(backup.read_bytes(),snapshot)
        target.write_bytes(b"broken")
        self.assertTrue(w.open_path(source))
        self.assertIn("编辑恢复",w.status.text())
        dialog=RecentProjects(w)
        self.assertIn((backup,True),dialog.entries)
        self.assertFalse(w.open_path(target))
        self.assertEqual(w.path,source)
        self.assertTrue(w.open_path(backup),w.status.text())
        self.assertNotEqual(w.path,source)
        self.assertEqual(source.read_bytes(),original)
        dialog.close()

    def test_save_as_failure_does_not_redirect_autosave(self):
        w = self.w
        self.assertTrue(w.persist())
        old = w.path, w.project.name
        w.cards["C"].click()
        with patch.object(project_store,"save_project",side_effect=OSError("full")):
            self.assertFalse(w.persist(w.path.with_name("elsewhere.nssproj")))
        self.assertEqual((w.path,w.project.name),old)
        self.assertTrue(w.dirty)
        self.assertTrue(w.flush())
        self.assertEqual(project_store.open_project(w.path)[0].workspace["settings"]["all"]["style"],"C")

    def test_recovery_captures_backup_before_flush(self):
        w = self.w
        w.cards["B"].click()
        w.persist()
        w.cards["D"].click()
        w.persist()
        backup = Path(str(w.path)+".bak")
        w.cards["E"].click()
        d = RecentProjects(w)
        d.activate(d.entries.index((backup,True)))
        self.assertEqual(w.settings()["all"]["style"],"B")
        self.assertNotEqual(w.path,backup)
        self.assertIn(w.path,w.recent_paths())
        self.assertEqual(project_store.open_project(backup)[0].workspace["settings"]["all"]["style"],"D")

    def test_failed_replace_preserves_recoverable_snapshot(self):
        import os
        w = self.w
        self.assertTrue(w.persist())
        source = w.path
        committed = source.read_bytes()
        legacy = Path(str(source)+".writing.zip")
        legacy.write_bytes(committed)
        old_time = w.project.updated_at
        w.cards["D"].click()
        replace = os.replace
        def fail(src, dst):
            if Path(dst) == source:
                raise PermissionError("locked")
            return replace(src,dst)
        with patch.object(project_store.os,"replace",side_effect=fail):
            self.assertFalse(w.persist())
        self.assertEqual(w.project.updated_at,old_time)
        self.assertEqual(source.read_bytes(),committed)
        snapshot, = source.parent.glob(source.name+".pending-*.writing.zip")
        w.cards["B"].click()
        self.assertTrue(w.persist())
        self.assertEqual(legacy.read_bytes(),committed)
        d = RecentProjects(w)
        self.assertIn((snapshot,True),d.entries)
        d.activate(d.entries.index((snapshot,True)))
        self.assertEqual(w.settings()["all"]["style"],"D")
        self.assertNotIn(w.path,(snapshot,source))
        self.assertEqual(project_store.open_project(source)[0].workspace["settings"]["all"]["style"],"B")

    def test_damaged_target_cannot_displace_backup(self):
        w = self.w
        self.assertTrue(w.persist())
        self.assertTrue(w.persist())
        backup = Path(str(w.path)+".bak")
        good = backup.read_bytes()
        w.path.write_bytes(b"broken")
        self.assertFalse(w.persist())
        self.assertEqual(backup.read_bytes(),good)
        self.assertEqual(w.path.read_bytes(),b"broken")
        w.path.write_bytes(good)

    def test_export_blocks_original_and_unconfirmed_extension(self):
        from PySide6.QtWidgets import QFileDialog,QMessageBox
        w=self.w
        source=w.path.with_name("existing.dxf")
        raw=w.assets[w.project.workspace["cad"]]
        for data, name in [(raw,source),(b"keep",source.with_suffix(""))]:
            source.write_bytes(data)
            with patch.object(QFileDialog,"getSaveFileName",return_value=(str(name),"")) as dialog, \
                 patch.object(QMessageBox,"question",return_value=QMessageBox.No), \
                 patch.object(planar,"export_plan") as write, patch.object(w,"pending_count",return_value=0):
                w.export_file()
                self.assertNotIn("dwg",dialog.call_args.args[-1].lower())
                write.assert_not_called()
                self.assertEqual(source.read_bytes(),data)

    def test_nested_curve_layer_roundtrip(self):
        w=self.w
        doc=ezdxf.new(units=4)
        inner=doc.blocks.new("inside")
        inner.add_circle((0,0),2000,dxfattribs={"layer":"STONE"})
        inner.add_circle((0,0),500,dxfattribs={"layer":"STONE"})
        inner.add_line((-3000,0),(3000,0),dxfattribs={"layer":"AXIS"})
        outer=doc.blocks.new("outside")
        outer.add_blockref("inside",(0,0),dxfattribs={"rotation":32})
        doc.modelspace().add_blockref("outside",(6000,9000),dxfattribs={"layer":"SITE"})
        path=w.path.parent/"nested.dxf"
        doc.saveas(path)
        raw=path.read_bytes()
        layer=planar.BLOCK_LAYER+"STONE"
        self.assertEqual(planar.drawing_layers(raw)[layer]["CIRCLE"],2)
        w.import_path(path,layers=[layer])
        self.assertEqual(len(w.boundaries),1,w.status.text())
        self.assertEqual(len(w.boundaries[0]["paths"]),2)
        self.assertTrue(w.persist())
        self.assertTrue(w.open_path(w.path),w.status.text())
        self.assertEqual(w.assets[w.project.workspace["cad"]],raw)
        self.assertEqual(len(w.boundaries[0]["paths"]),2)

    def test_failure_cycle_focus_and_checkpoint_interrupt(self):
        from unittest.mock import Mock
        w=self.w
        ws=w.project.workspace
        w.save_issues(ws,None,{"1":"one","2":"two"})
        w.draw()
        self.assertFalse(w.find_failure.isHidden())
        for i in (1,2,1):
            w.find_failure.click()
            self.assertEqual(w.region.currentIndex(),i)
            self.assertEqual(w.canvas.highlight.path(),w.canvas.regions[i-1])
        job=Mock()
        w.job=job
        w.run_ids=[1,2]
        w.cancelled=False
        batch={"ids":[1,2],"digests":{},"completed":{}}
        try:
            with patch.object(w,"sender",return_value=job), patch.object(w,"interrupted_batch",return_value=batch), patch.object(w,"persist",return_value=False):
                w.checkpoint_region(1,{"faces":[]})
            self.assertTrue(w.dirty and w.cancelled and w.checkpoint_failed)
            job.requestInterruption.assert_called_once()
            self.assertEqual(batch["completed"]["1"],{"faces":[]})
        finally:
            w.job=None

    def test_corrupt_recovery_leaves_active_project(self):
        w = self.w
        old = w.project.project_id
        bad = w.path.with_name("bad.writing.zip")
        bad.write_bytes(b"truncated")
        self.assertFalse(w.open_path(bad,True))
        self.assertEqual(w.project.project_id,old)
        self.assertEqual(len(w.boundaries),2)

    def test_block_native_circle_and_unsupported_transform(self):
        doc = ezdxf.new("R2010",units=4)
        doc.blocks.new("circle").add_circle((0,0),500)
        ins = doc.modelspace().add_blockref("circle",(1200,1500),dxfattribs={"xscale":2,"yscale":2})
        def view():
            stream = StringIO()
            doc.write(stream)
            return planar.calculation_view(stream.getvalue().encode(doc.output_encoding))
        region, = planar.inspect(view())
        self.assertAlmostEqual(region["outer_area_mm2"],3141592.65,delta=50)
        self.assertIn(b"CIRCLE",view())
        ins.dxf.yscale=1
        with self.assertRaises(ValueError):
            view()

    def test_small_closed_curve_capacity_independent_of_orientation(self):
        from math import pi, sin, cos
        planar.engine_path()
        from arc_sites import boundary_capacity
        def ring(a,b,n):
            return [(a*cos(i*2*pi/n),b*sin(i*2*pi/n)) for i in range(n+1)]
        for a,b in ((1800,1800),(2120,1526)):
            points = ring(a,b,1000)
            count = boundary_capacity([points],0)
            self.assertGreater(count, 18)
            self.assertEqual(count,boundary_capacity([points[::-1]],0))
            self.assertEqual(100,boundary_capacity([points],100))
        self.assertEqual(0,boundary_capacity([ring(1800,1800,24)],0))
        self.assertEqual(0,boundary_capacity([ring(5000,5000,1500)],0))
