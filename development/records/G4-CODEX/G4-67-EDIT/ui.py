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
    w.import_path(cad)
    w.cards["C"].click()
    w.sizes[0].setValue(1800)
    w.sizes[1].setValue(1200)
    w.accept_layout([layout])
    w.show()
    app.processEvents()
    assert w.layouts==[layout]
    w.edit_board.setChecked(True)
    w.apply_board(0,"R1-M04","lock",0,None)
    assert w.layouts[0]["locked_stones"]==["R1-M04"]
    w.start()
    assert not w.busy() and "锁定" in w.status.text()
    original=w.layouts
    w.apply_board(0,"R1-M01","size",5.,layout["faces"][0]["center"])
    wait(w)
    changed=w.layouts
    assert changed!=original
    assert changed[0]["faces"][3]==layout["faces"][3]
    w.restore(w.commands.undo)
    assert w.layouts==original
    w.restore(w.commands.redo)
    assert w.layouts==changed
    print("lock, protected generation, edit, undo, redo OK",flush=True)
    w.apply_board(0,"R1-M04","size",5.,layout["faces"][3]["center"])
    wait(w)
    assert w.layouts==changed
    assert w.persist()
    data=w.path
    w.close()
    other=Workbench()
    other.open_path(data)
    assert other.layouts==changed
    print("reopen OK",flush=True)
    for mode in ("size","bend","shape"):
        d=changed[0] if mode=="size" else json.loads((root/f"{mode}.json").read_bytes())
        report=planar.export_plan(other.raw,[d],root/f"{mode}.dxf")
        (root/f"{mode}-readback.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf8")
        print(mode,report["faces"],report["seams"],report["regions"][0]["closure_error_mm2"],flush=True)
        assert report["regions"][0]["closure_error_mm2"]==0
    other.resize(1366,768)
    other.show()
    app.processEvents()
    other.canvas.fit()
    other.grab().save(str(root/"workbench.png"))
    other.close()
