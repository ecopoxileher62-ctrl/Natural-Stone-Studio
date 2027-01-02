import sys,os,ctypes,traceback
from pathlib import Path
root=Path(__file__).resolve().parent
sys.stdout=sys.stderr=open(root/(Path(__file__).stem+".log"),"w",encoding="utf8",buffering=1)
assert not ctypes.windll.shell32.IsUserAnAdmin() and sys.flags.isolated
print("isolated without admin",sys.executable)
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
    return json.loads((root.parent/"G4-80-COMPOUND"/name).read_bytes())

for label,ops in [("curve",[read("curve-case.json")]),("cross",[read("../G4-78-SHAPE/cuts.json")[0]]),("rejoin",[read("join.json")])]:
    layout=(read("../G4-30-CURVES/final/concave_hole/1/layout.json") if label=="curve" else
            read("fixture.json") if label=="cross" else reopened)
    if label=="curve":
        layout["locked_stones"]=[next(f["number"] for f in layout["faces"] if f["number"] not in ops[0]["click"]["selected"])]
    names=set.union(*(set(op["click"]["selected"]) for op in ops))&{f["number"] for f in layout["faces"]}
    print(label,names,layout.get("locked_stones"))
    with TemporaryDirectory() as temp:
        w=Workbench()
        w.path=Path(temp)/"编辑.nssproj"
        w.import_path(root.parent/"G4-70-BLANK/bridge.dxf" if label!="curve" else root.parent.parent/"G0-CURVE-SUPPORT/work/curve-inputs/concave_hole.dxf")
        w.cards[layout["request"]["style"]].click()
        w.sizes[0].setValue(layout["request"]["size"][0])
        w.sizes[1].setValue(1200)
        w.accept_layout([layout])
        original=json.loads(json.dumps(w.layouts))
        dlg=GeometryDialog(w,layout,names)
        dlg.show()
        app.processEvents()
        for i,op in enumerate(ops):
            dlg.mode.setCurrentIndex(dlg.mode.findData(op["mode"]))
            dlg.target.setCurrentText(op["number"])
            dlg.focus()
            if label=="rejoin":
                dlg.merge_btn.click()
            else:
                a,z=op["click"]["start"],op["click"]["end"]
                assert dlg.begin(a)==a
                dlg.draft(a,z)
                assert not dlg.overlay.path().isEmpty(),dlg.note.text()
                dlg.submit(a,z)
            deadline=time.monotonic()+60
            while dlg.job and time.monotonic()<deadline:
                app.processEvents()
                time.sleep(.015)
            print(dlg.note.text())
            assert dlg.confirm.isEnabled()
            if i+1<len(ops):
                dlg.stage.click()
                assert dlg.back.isEnabled()
        dlg.grab().save(str(root/(label+".png")))
        if label=="curve":
            assert dlg.candidate

            dlg.stage.click()
            dlg.back.click()
            assert dlg.data==layout
            dlg.reject()
            assert w.layouts==original
            print("back cancel OK")
            dlg=GeometryDialog(w,layout,names)
            dlg.show()
            app.processEvents()
            dlg.mode.setCurrentIndex(dlg.mode.findData("rim"))
            dlg.submit(a,z)
            while dlg.job and time.monotonic()<deadline:
                app.processEvents()
                time.sleep(.015)
        dlg.confirm.click()
        assert dlg.result()
        w.commit_board(dlg.candidate,dlg.mode.currentText())
        after=w.layouts
        print("parts",after[0].get("joint_parts"),"runs",after[0].get("joint_runs"))
        assert after!=original
        assert all(f in after[0]["faces"] for f in original[0]["faces"] if f["number"] not in names)
        assert after[0].get("locked_stones")==layout.get("locked_stones")
        print(after[0]["manual_edits"][-1])
        w.restore(w.commands.undo)
        assert w.layouts==original
        w.restore(w.commands.redo)
        assert w.layouts==after and w.persist()
        again=Workbench()
        assert again.open_path(w.path) and again.layouts==after
        report=planar.export_plan(again.raw,again.layouts,root/(label+".dxf"))
        import shutil
        shutil.copyfile(w.path,root/(label+".nssproj"))
        reopened=again.layouts[0]
        if label=="rejoin":
            base=read("fixture.json")
            assert reopened["seams"]==base["seams"]
            assert reopened["joint_parts"]==base["joint_parts"]
            assert {f["number"]:f["ring"] for f in reopened["faces"]}=={f["number"]:f["ring"] for f in base["faces"]}
        again.close()
        (root/(label+".json")).write_text(json.dumps(report,indent=2))
        assert all(max(d["closure_error_mm2"],d["coverage_error_mm2"])<1e-12 if label=="curve" else d["closure_error_mm2"]==d["coverage_error_mm2"]==0 for d in report["regions"])
        print("undo redo save reopen DXF OK",report["faces"])
        w.restore(w.commands.undo)
        w.close()

print('PASS')
