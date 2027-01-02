"""Run from the staged isolated interpreter. Transfer only the project and hashes."""
from pathlib import Path
import hashlib, json, os, shutil, sys, tempfile, time, platform
from unittest.mock import patch
from PySide6.QtCore import Qt, QStandardPaths
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
from nss_app.ui.main_window import install_chinese_font
from nss_app.ui.workbench import Workbench, LayerPicker
from nss_app.services import planar
import ezdxf

base = Path(__file__).resolve().parent
package = Path(sys.executable).parents[1]
assert sys.flags.isolated and all(Path(p).resolve().is_relative_to(package) for p in sys.path)
print(platform.platform(),sys.version,sys.argv[1])
QStandardPaths.setTestModeEnabled(True)
app = QApplication([])
app.setStyle("Fusion")
install_chinese_font(app)
w = Workbench()
w.show()
app.processEvents()

def fingerprints():
    return {str(v["request"]["region"]): hashlib.sha256(json.dumps(v,sort_keys=True).encode()).hexdigest()
            for v in w.layouts}

def generate():
    start = time.monotonic()
    w.generate.click()
    while w.busy():
        app.processEvents()
        time.sleep(.05)
        if time.monotonic()-start > 240:
            raise TimeoutError(w.status.text())
    print(w.status.text(),fingerprints())
    assert len(w.layouts)==2 and not w.pending_count(), w.status.text()

with tempfile.TemporaryDirectory() as tmp:
    w.root=Path(tmp)/"独立用户"
    project=base/"transfer.nssproj"
    expected=base/"fingerprints.json"
    if sys.argv[1]=="create":
        doc=ezdxf.readfile(base.parent/"G4-54-CONTOURS"/"arc.dxf")
        space=doc.modelspace()
        space.add_lwpolyline([(5500,0),(9500,0),(9500,3000),(5500,3000)],close=True)
        guide=space.add_line((-200,1500),(10000,1500)).dxf.handle
        doc.layers.add("图框")
        space.add_lwpolyline([(-500,-500),(11000,-500),(11000,5000),(-500,5000)],close=True,dxfattribs={"layer":"图框"})
        cad=base/"two.dxf"
        doc.saveas(cad)
        dialog=LayerPicker(w,cad.read_bytes())
        dialog.table.item(0,0).setCheckState(Qt.Checked)
        dialog.check()
        assert not dialog.confirm.isEnabled()
        dialog.toggle_handle(guide)
        dialog.check()
        assert dialog.confirm.isEnabled(),dialog.note.text()
        w.import_path(cad,layers=dialog.selected(),excluded=dialog.excluded())
        assert len(w.boundaries)==2,w.status.text()
        w.path=Path(tmp)/"原项目.nssproj"
        generate()
        assert w.persist()
        with patch.object(QFileDialog,"getSaveFileName",return_value=(str(project),"")):
            w.transfer_copy()
        print(w.status.text())
        assert project.exists() and "已校验" in w.status.text()
        expected.write_text(json.dumps(fingerprints(),indent=2))
    else:
        src=Path(tmp)/"异机 & 新目录"
        src.mkdir()
        target=src/project.name
        shutil.copyfile(project,target)
        assert w.open_path(target), w.status.text()
        old=json.loads(expected.read_text())
        assert fingerprints()==old
        w.pick_region(2)
        w.stone_scale.setCurrentIndex(w.stone_scale.findData("small"))
        w.edit()
        assert w.pending_count()==1
        generate()
        new=fingerprints()
        assert old["1"]==new["1"] and old["2"]!=new["2"]
        assert w.persist()
        w.new()
        assert w.open_path(target) and fingerprints()==new
        dest=base/"verified.dxf"
        def record(*args):
            report=export_plan(*args)
            (base/"readback.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf8")
            print(json.dumps(report,ensure_ascii=False))
            assert len(report["regions"])==2 and report["curved_boundary"]
            assert all(r["closure_error_mm2"]<=1e-5 and r["coverage_error_mm2"]<=1e-5 for r in report["regions"])
            return report
        export_plan=planar.export_plan
        with patch.object(QMessageBox,"question",return_value=QMessageBox.Yes), patch.object(
                QFileDialog,"getSaveFileName",return_value=(str(dest),"")),patch.object(
                planar,"export_plan",side_effect=record) as export:
            w.export_file()
        print(w.status.text())
        assert export.called and "已导出" in w.status.text()
        doc=ezdxf.readfile(dest)
        assert doc.units==4 and not doc.audit().has_errors
        print("DXF",len(doc.modelspace()),"entities")
        shutil.copyfile(target,base/"after.nssproj")
    w.close()
    print("PASS")
