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
    while w.busy() and time.monotonic()-start<315:
        app.processEvents()
        time.sleep(.02)
    assert not w.busy()
    print(w.status.text(),flush=True)

with TemporaryDirectory() as temp:
    w=Workbench()
    w.resize(1366,768)
    w.path=Path(temp)/"编辑.nssproj"
    cad=Path("application/fixtures/single_region_with_hole.dxf")
    layout=json.loads((root.parent/"G4-30-CURVES/regression/single_region_with_hole/1/layout.json").read_bytes())
    w.import_path(cad)
    w.cards["A"].click()
    w.sizes[0].setValue(1200)
    w.sizes[1].setValue(1200)
    w.accept_layout([layout])
    w.show()
    app.processEvents()
    w.edit_board.setChecked(True)
    w.apply_board(0,"R1-Mw04","lock",0,None)
    original=w.layouts
    def step(name,mode,pt,count):
        before=w.layouts
        w.apply_board(0,name,mode,1,pt)
        wait(w)
        after=w.layouts
        assert before!=after and layout["faces"][3] in after[0]["faces"]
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
        result=planar.export_plan(w.raw,after,root/(mode+"-hole.dxf"))
        (root/(mode+"-hole.json")).write_text(json.dumps(result,indent=2),encoding="utf8")
        assert all(d["closure_error_mm2"]==d["coverage_error_mm2"]==0 for d in result["regions"])
        print(mode,"undo, redo, reopen, DXF OK",result["faces"])
        assert result["regions"][0]["holes"]==1
        assert len(after[0]["joint_widths_mm"])==len(after[0]["seams"])
        (root/(mode+"-layout.json")).write_text(json.dumps(after[0]),encoding="utf8")
    step("R1-Sw02","free",layout["faces"][1]["center"],55)
    w.restore(w.commands.undo)
    step("R1-Pw01","split",layout["faces"][0]["center"],56)
    piece=w.layouts[0]["faces"][-1]
    line=w.layouts[0]["seams"][-1]
    step(piece["number"],"merge",line[len(line)//2],55)
    w.restore(w.commands.undo)
    w.restore(w.commands.undo)
    assert w.layouts==original
    step("R1-Mw04","partition",None,56)
    w.close()
