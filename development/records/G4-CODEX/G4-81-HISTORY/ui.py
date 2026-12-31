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

cad=root.parent/"G4-29-MATRIX/B43.dxf"
def read(name):
    return json.loads((root/name).read_bytes())

base=read("../G4-70-BLANK/bridge-43.json")
cuts=read("../G4-78-SHAPE/cuts.json")
names=set.union(*(set(op["click"]["selected"]) for op in cuts))&{f["number"] for f in base["faces"]}
def rings(data):
    return {f["number"]:f["ring"] for f in data["faces"]}
def submit(dlg,mode,op=None):
    dlg.mode.setCurrentIndex(dlg.mode.findData(mode))
    if mode=="cut":
        dlg.target.setCurrentText(op["number"])
        a,z=op["click"]["start"],op["click"]["end"]
        assert dlg.begin(a)==a
        dlg.draft(a,z)
        dlg.submit(a,z)
    else:
        if mode=="history":
            dlg.versions.setCurrentIndex(dlg.versions.findData(key))
        dlg.merge_btn.click()
    deadline=time.monotonic()+90
    while dlg.job and time.monotonic()<deadline:
        app.processEvents()
        time.sleep(.015)
    print(mode,dlg.note.text())
    assert dlg.confirm.isEnabled()
def commit(w,dlg,label):
    before=w.layouts
    dlg.grab().save(str(root/(label+".png")))
    if not dlg.result():dlg.confirm.click()
    w.commit_board(dlg.candidate,label)
    after=w.layouts
    assert after!=before
    assert all(f in after[0]["faces"] for f in before[0]["faces"] if f["number"] not in dlg.steps[0][1])
    assert after[0]["locked_stones"]==base["locked_stones"]
    w.restore(w.commands.undo)
    assert w.layouts==before
    w.restore(w.commands.redo)
    assert w.layouts==after and w.persist()
    other=Workbench()
    assert other.open_path(w.path) and other.layouts==after
    report=planar.export_plan(other.raw,other.layouts,root/(label+".dxf"))
    (root/(label+".json")).write_text(json.dumps(report,indent=2))
    assert all(d["closure_error_mm2"]==d["coverage_error_mm2"]==0 for d in report["regions"])
    print(label,report["faces"],"undo redo reopen export OK")
    w.close()
    return other
with TemporaryDirectory() as temp:
    w=Workbench()
    w.path=Path(temp)/"连续编辑.nssproj"
    w.import_path(root.parent/"G4-70-BLANK/bridge.dxf")
    w.cards["A"].click()
    for size in w.sizes[:2]:size.setValue(1200)
    w.accept_layout([base])
    key=w.history.currentData()
    dlg=GeometryDialog(w,w.layouts[0],names)
    dlg.show()
    app.processEvents()
    for op in cuts:
        submit(dlg,"cut",op)
        dlg.stage.click()
    edited=dlg.data
    dlg.restart.click()
    assert dlg.data==base
    dlg.redo_step.click()
    dlg.redo_step.click()
    assert dlg.data==edited
    dlg.back.click()
    dlg.redo_step.click()
    dlg.save_steps.click()
    w=commit(w,dlg,"double")
    selected=set(rings(edited))-(set(rings(base))-names)
    dlg=GeometryDialog(w,w.layouts[0],selected)
    dlg.show()
    app.processEvents()
    submit(dlg,"rejoin")
    dlg.stage.click()
    submit(dlg,"rejoin")
    assert rings(dlg.candidate)==rings(base) and dlg.candidate["seams"]==base["seams"]
    w=commit(w,dlg,"twice")
    w.history.setCurrentIndex(2)
    assert w.layouts[0]==edited
    dlg=GeometryDialog(w,w.layouts[0],selected)
    dlg.show()
    app.processEvents()
    submit(dlg,"history")
    assert rings(dlg.candidate)==rings(base)
    w=commit(w,dlg,"history")
    w.close()

base=read("../G4-79-RIM/variable.json")
op=read("../G4-79-RIM/merges.json")["merge3"]
names=set(op["click"]["selected"])
excluded=next(n for n in rings(base) if n not in names and n not in base["locked_stones"])
with TemporaryDirectory() as temp:
    w=Workbench()
    w.path=Path(temp)/"局部合并.nssproj"
    w.import_path(cad)
    w.cards["A"].click()
    w.sizes[0].setValue(1800)
    w.sizes[1].setValue(1200)
    w.accept_layout([base])
    key=w.history.currentData()
    dlg=GeometryDialog(w,base,names|{excluded})
    dlg.show()
    app.processEvents()
    dlg.mode.setCurrentIndex(dlg.mode.findData("combine"))
    dlg.toggle_merge(excluded,False)
    submit(dlg,"combine")
    assert all(f in dlg.candidate["faces"] for f in base["faces"] if f["number"] not in names)
    w=commit(w,dlg,"subset")
    active=set(rings(w.layouts[0]))-(set(rings(base))-names)
    dlg=GeometryDialog(w,w.layouts[0],active)
    dlg.show()
    app.processEvents()
    submit(dlg,"history")
    assert rings(dlg.candidate)==rings(base)
    w=commit(w,dlg,"unmerge")
    w.close()
