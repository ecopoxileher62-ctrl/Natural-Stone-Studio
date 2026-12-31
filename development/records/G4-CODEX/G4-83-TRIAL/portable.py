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
cases=json.loads((root.parent/"G4-77-EDIT/cases.json").read_bytes())
cad=root.parent/"G4-29-MATRIX/B43.dxf"
layout=json.loads((root.parent/"G4-66-FIELD/field/C-1-1800-standard/1/layout.json").read_bytes())
import os,sys,subprocess
assert sys.flags.isolated
print(sys.executable,flush=True)
from nss_app.ui.workbench import PlanCenter,RecentProjects
from copy import deepcopy
from tempfile import TemporaryDirectory
def run(folder,crash):
    w=Workbench()
    w.setAttribute(Qt.WA_DontShowOnScreen)
    w.root=folder
    w.path=folder/"test.nssproj"
    w.import_path(root.parent/"G4-77-EDIT/two.dxf")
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

    layout["locked_stones"]=["R1-M04"]
    other["locked_stones"]=["R2-M04"]
    w.accept_layout([layout,other])
    w.show()
    app.processEvents()
    w.edit_board.setChecked(True)
    original=deepcopy(w.layouts)
    first=w.history.currentData()
    spec=cases["node"]["click"]
    picks={(i,n.replace("R1-",f"R{i}-")) for n in spec["selected"] for i in (1,2)}
    def edit(skip=False,cancel=False):
        w.show_picks(picks)
        def drive(i):
            dlg=app.activeModalWidget()
            assert isinstance(dlg,GeometryDialog)
            if i==2 and cancel:
                dlg.reject()
                return
            if i==2 and skip:
                dlg.skip.click()
                return
            a,z=([spec[k][0]+(i-1)*16000,spec[k][1]] for k in ("start","end"))
            dlg.submit(a,z)
            def finish():
                if dlg.job:
                    QTimer.singleShot(50,finish)
                    return
                print(i,dlg.note.text(),flush=True)
                if not dlg.confirm.isEnabled():
                    dlg.reject()
                    return
                if crash and i==1:
                    dlg.stage.click()
                    print("checkpoint",dlg.note.text(),flush=True)
                    os._exit(23)
                dlg.grab().save(str(root/f"preview{i}.png"))
                dlg.confirm.click()
                if i==1:QTimer.singleShot(150,lambda:drive(2))
            QTimer.singleShot(50,finish)
        QTimer.singleShot(140,lambda:drive(1))
        w.edit_selection()
    edit()
    both=w.layouts
    assert all(x!=y for x,y in zip(original,both)),w.status.text()
    second=w.history.currentData()
    assert not list(folder.glob("*.edits-*"))
    for i,row in enumerate(original,1):
        assert all(f in both[i-1]["faces"] for f in row["faces"] if (i,f["number"]) not in picks)
        assert both[i-1]["locked_stones"]==row["locked_stones"]
    w.restore(w.commands.undo)
    assert w.layouts==original
    w.restore(w.commands.redo)
    assert w.layouts==both
    print("batch undo redo, unselected and locked OK")
    w.history.setCurrentIndex(1)
    edit(cancel=True)
    assert w.layouts==original and w.history.count()==3
    assert not list(folder.glob("*.edits-*"))
    print("cancel after region 1 OK")
    edit(True)
    assert w.layouts==[both[0],original[1]]
    third=w.history.currentData()
    dlg=PlanCenter(w)
    dlg.left.setCurrentIndex(dlg.left.findData(first))
    for i,k in enumerate([third,second]):
        combo=dlg.table.cellWidget(i,6)
        combo.setCurrentIndex(combo.findData(k))
    dlg.show()
    app.processEvents()
    dlg.grab().save(str(root/"plan.png"))
    dlg.combine()
    assert dlg.result() and w.layouts==both,dlg.note.text()
    assert w.persist()
    check=Workbench()
    check.root=folder
    assert check.open_path(w.path) and check.layouts==both
    export(check,"combined")
    print("skip, three versions, save reopen OK")
    check.close()
    w.close()

def export(w,label):
    report=planar.export_plan(w.raw,w.layouts,root/(label+".dxf"))
    (root/(label+".json")).write_text(json.dumps(report,indent=2))
    assert len(report["regions"])==2
    assert all(r["closure_error_mm2"]==r["coverage_error_mm2"]==0 for r in report["regions"])

if len(sys.argv)>1:
    run(Path(sys.argv[1]),True)
else:
    with TemporaryDirectory() as temp:
        folder=Path(temp)
        child=subprocess.run([sys.executable,"-u",__file__,temp],timeout=100)
        assert child.returncode==23,child
        snapshot=next(folder.glob("*.edits-*.autosave.nssproj"))
        w=Workbench()
        w.root=folder
        original=folder/"test.nssproj"
        raw=original.read_bytes()
        assert w.open_path(original)
        data=w.layouts
        dlg=RecentProjects(w)
        dlg.populate([original])
        assert (snapshot,True) in dlg.entries
        assert w.open_path(snapshot) and w.path!=original and w.path!=snapshot
        assert raw==original.read_bytes() and w.layouts[1]==data[1] and w.layouts[0]!=data[0]
        export(w,"recovered")
        print("abrupt exit recovered copy, original unchanged")
        w.close()
    with TemporaryDirectory() as temp:
        run(Path(temp),False)
