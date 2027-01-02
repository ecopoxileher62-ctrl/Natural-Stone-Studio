from pathlib import Path
import sys, time, tempfile, shutil, json
import ezdxf, nss_app
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF, QStandardPaths
from PySide6.QtTest import QTest
from nss_app.ui.workbench import Workbench, LayerPicker
from nss_app.services import planar
root = Path(__file__).resolve().parent
pkg = Path(sys.executable).parents[1]
print(sys.version, sys.flags.isolated, sys.path)
assert sys.flags.isolated and all(Path(p).resolve().is_relative_to(pkg) for p in sys.path)
samples = root.parent / "G4-54-CONTOURS"
QStandardPaths.setTestModeEnabled(True)
app = QApplication([])
app.setStyle("Fusion")
from nss_app.ui.main_window import install_chinese_font
install_chinese_font(app)
w = Workbench()
w.resize(1366,720)
w.show()
with tempfile.TemporaryDirectory() as tmp:
    w.root = Path(tmp)/"新用户"
    for label in ["图层","图块","多版"]:
        w.new()
        folder = Path(tmp)/label
        folder.mkdir()
        f = folder/(label+".nssproj")
        shutil.copyfile(root.parent/"G4-56-TRANSFER"/f.name, f)
        assert w.open_path(f), w.status.text()
        print(label,len(w.boundaries),w.history.count()-1)
        if label == "多版":
            w.history.setCurrentIndex(1)
            w.rollback.click()
            assert w.history.count()==6
        if label == "图层":
            assert len(w.boundaries)==2
    w.new()
    for name in ["arc","ellipse","bulge","concave","island","gap","selfcross"]:
        try:
            regions=planar.inspect(planar.calculation_view((samples/(name+".dxf")).read_bytes()))
        except ValueError as exc:
            assert name in ["gap","selfcross"]
            print(name,exc)
        else:
            assert name not in ["gap","selfcross"]
            print(name,len(regions))
    doc=ezdxf.readfile(samples/"segments.dxf")
    h=doc.modelspace().add_line((-1200,1650),(3200,1650)).dxf.handle
    path=root/"mixed.dxf"
    doc.saveas(path)
    d=LayerPicker(w,path.read_bytes())
    d.show()
    app.processEvents()
    d.table.item(0,0).setCheckState(Qt.Checked)
    d.check()
    print(d.note.text())
    assert not d.confirm.isEnabled()
    v=d.preview
    QTest.mouseClick(v.viewport(),Qt.LeftButton,pos=v.mapFromScene(QPointF(1000,-1650)))
    assert d.excluded()=={h},d.excluded()
    d.check()
    assert d.confirm.isEnabled(),d.note.text()
    print(h,d.note.text())
    d.grab().save(str(root/"picker.png"))
    d.accept()
    w.import_path(path,layers=d.selected(),excluded=d.excluded())
    assert len(w.boundaries)==1,w.status.text()
    key=w.cad_digest()
    print(w.settings())
    w.start()
    while w.busy():
        app.processEvents()
        time.sleep(.05)
    print(w.status.text())
    assert w.layouts and w.persist(Path(tmp)/"mixed.nssproj")
    shutil.copyfile(Path(tmp)/"mixed.nssproj",root/"mixed.nssproj")
    w.new()
    assert w.open_path(root/"mixed.nssproj"),w.status.text()
    assert w.cad_digest()==key and w.assets[w.project.workspace["cad"]]==path.read_bytes()
    app.processEvents()
    w.fit_views()
    w.grab().save(str(root/"desktop.png"))
    result=planar.export_plan(w.raw,w.layouts,root/"plan.dxf")
    (root/"readback.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    assert all(r["closure_error_mm2"]<=1e-5 for r in result["regions"])
    print(result["faces"],result["seams"],result["deviations"],"PASS")
    w.close()
