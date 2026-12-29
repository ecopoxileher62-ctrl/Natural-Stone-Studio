from pathlib import Path
import json,time
from PySide6.QtWidgets import QApplication
from nss_app.ui.workbench import Workbench
from nss_app.services import planar
from tempfile import TemporaryDirectory

root=Path(__file__).resolve().parent
app=QApplication.instance() or QApplication([])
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
    def step(name,mode,pt,count):
        before=w.layouts
        w.apply_board(0,name,mode,1,pt)
        wait(w)
        after=w.layouts
        assert before!=after and after[1]==other and layout["faces"][3] in after[0]["faces"]
        assert len(after[0]["faces"])==count
        w.restore(w.commands.undo)
        assert w.layouts==before
        w.restore(w.commands.redo)
        assert w.layouts==after
        assert w.persist()
        again=Workbench()
        again.open_path(w.path)
        assert again.layouts==after
        again.close()
        result=planar.export_plan(w.raw,after,root/(mode+"-two.dxf"))
        (root/(mode+"-two.json")).write_text(json.dumps(result,indent=2),encoding="utf8")
        assert all(d["closure_error_mm2"]==d["coverage_error_mm2"]==0 for d in result["regions"])
        print(mode,"undo, redo, reopen, DXF OK",result["faces"])
    step("R1-Pw79","free",layout["faces"][78]["center"],144)
    w.restore(w.commands.undo)
    step("R1-Pw13","split",layout["faces"][12]["center"],145)
    piece=w.layouts[0]["faces"][-1]
    line=w.layouts[0]["seams"][-1]
    step(piece["number"],"merge",line[len(line)//2],144)
    w.restore(w.commands.undo)
    w.restore(w.commands.undo)
    assert w.layouts==original
    w.apply_board(0,"R1-M04","regenerate",1,None)
    wait(w)
    changed=w.layouts
    assert changed!=original
    assert changed[1]==other and changed[0]["faces"][3]==layout["faces"][3]
    print("changed",sum(a!=b for a,b in zip(layout["faces"],changed[0]["faces"])),flush=True)
    w.restore(w.commands.undo)
    assert w.layouts==original
    w.restore(w.commands.redo)
    assert w.layouts==changed
    assert w.persist()
    path=w.path
    w.close()
    reopened=Workbench()
    reopened.open_path(path)
    assert reopened.layouts==changed
    print("lock, other region, undo, redo, reopen OK",flush=True)
    (root/"result.json").write_text(json.dumps(changed[0]),encoding="utf8")
    report=planar.export_plan(reopened.raw,reopened.layouts,root/"two-out.dxf")
    (root/"readback.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print(report["faces"],report["seams"],[d["closure_error_mm2"] for d in report["regions"]])
    assert len(report["regions"])==2 and all(d["closure_error_mm2"]==0 for d in report["regions"])
    reopened.close()
