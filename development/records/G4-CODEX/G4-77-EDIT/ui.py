from pathlib import Path
import json,time
from PySide6.QtWidgets import QApplication
from nss_app.ui.workbench import Workbench
from nss_app.services import planar
from tempfile import TemporaryDirectory

root=Path(__file__).resolve().parent
app=QApplication.instance() or QApplication([])
from PySide6.QtGui import QFontDatabase
from PySide6.QtCore import QPointF,Qt,QTimer
from PySide6.QtTest import QTest
from nss_app.ui.workbench import GeometryDialog
QFontDatabase.addApplicationFont("C:/Windows/Fonts/msyh.ttc")
cases=json.loads((root/"cases.json").read_bytes())
cad=root.parent/"G4-29-MATRIX/B43.dxf"
layout=json.loads((root.parent/"G4-66-FIELD/field/C-1-1800-standard/1/layout.json").read_bytes())
def wait(w):
    start=time.monotonic()
    while w.busy() and time.monotonic()-start<70:
        app.processEvents()
        time.sleep(.02)
    assert not w.busy()
    print(w.status.text(),flush=True)

with TemporaryDirectory() as temp:
    w=Workbench()
    w.resize(1366,768)
    w.path=Path(temp)/"编辑.nssproj"
    import ezdxf
    doc=ezdxf.readfile(cad)
    model=doc.modelspace()
    model.add_entity(model[0].copy().translate(16000,0,0))
    cad=root/"two.dxf"
    doc.saveas(cad)
    w.import_path(cad)
    other=json.loads(json.dumps(layout))
    other["request"]["region"]=2
    other["origin"][0]+=16000
    for f in other["faces"]:
        f["number"]=f["number"].replace("R1-","R2-")
        for pt in f["ring"]+[f["center"]]:
            pt[0]+=16000
    for line in other["seams"]:
        for pt in line:
            pt[0]+=16000
    w.cards["C"].click()
    w.sizes[0].setValue(1800)
    w.sizes[1].setValue(1200)
    w.accept_layout([layout,other])
    w.show()
    app.processEvents()
    assert w.layouts==[layout,other]
    w.edit_board.setChecked(True)
    w.apply_board(0,"R1-M04","lock",0,None)
    assert w.layouts[0]["locked_stones"]==["R1-M04"]
    original=w.layouts
    # A checked preview and a running check are both cancellable.
    for state in ("during","after"):
        before=w.history.currentData()
        spec=cases["node"]
        dlg=GeometryDialog(w,layout,set(spec["click"]["selected"]))
        dlg.show()
        app.processEvents()
        dlg.submit(spec["click"]["start"],spec["click"]["end"])
        if state=="during":
            dlg.reject()
        until=time.monotonic()+30
        while dlg.job and time.monotonic()<until:
            app.processEvents()
            time.sleep(.01)
        assert not dlg.job
        if state=="after":
            assert dlg.candidate and dlg.confirm.isEnabled()
            dlg.reject()
        assert not dlg.isVisible() and w.layouts==original and w.history.currentData()==before
        dlg.deleteLater()
        print("cancel",state,"OK")
    for label in ("node","group","cut","bow"):
        mode="cut" if label=="bow" else label
        spec=cases[mode]
        names=spec["click"]["selected"]
        w.show_picks({(1,n) for n in names})
        print(mode,names)
        def drive():
            dlg=app.activeModalWidget()
            assert isinstance(dlg,GeometryDialog)
            dlg.mode.setCurrentIndex(dlg.mode.findData(mode))
            dlg.target.setCurrentText(spec["number"])
            if label=="bow":
                dlg.bow.setValue(-60.93)
                dlg.skew.setCurrentIndex(2)
            dlg.focus()
            view=dlg.view
            def point(q):
                return view.mapFromScene(QPointF(q[0],-q[1]))
            a,z=map(point,[spec["click"]["start"],spec["click"]["end"]])
            print("drag",a,z,"nodes",len(dlg.nodes))
            QTest.mousePress(view.viewport(),Qt.LeftButton,Qt.NoModifier,a)
            QTest.mouseMove(view.viewport(),z)
            dlg.grab().save(str(root/(label+"-drag.png")))
            QTest.mouseRelease(view.viewport(),Qt.LeftButton,Qt.NoModifier,z)
            def finish():
                if dlg.job:
                    QTimer.singleShot(40,finish)
                    return
                print("result",dlg.note.text())
                dlg.grab().save(str(root/(label+"-preview.png")))
                if dlg.confirm.isEnabled():
                    dlg.confirm.click()
                else:
                    dlg.reject()
            QTimer.singleShot(40,finish)
        QTimer.singleShot(150,drive)
        w.edit_selection()
        after=w.layouts
        assert after!=original and after[1]==other
        assert after[0]["locked_stones"]==["R1-M04"]
        for face in layout["faces"]:
            if face["number"] not in names:
                assert face in after[0]["faces"]
        print(after[0]["manual_edits"][-1])
        w.restore(w.commands.undo)
        assert w.layouts==original
        w.restore(w.commands.redo)
        assert w.layouts==after and w.persist()
        again=Workbench()
        assert again.open_path(w.path) and again.layouts==after
        report=planar.export_plan(again.raw,again.layouts,root/(label+".dxf"))
        again.close()
        (root/(label+".json")).write_text(json.dumps(report,indent=2))
        assert all(d["closure_error_mm2"]==d["coverage_error_mm2"]==0 for d in report["regions"])
        print("undo redo save reopen DXF OK",report["faces"])
        w.restore(w.commands.undo)
    w.close()
