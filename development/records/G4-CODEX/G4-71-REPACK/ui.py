from pathlib import Path
import json,time
from PySide6.QtWidgets import QApplication
from nss_app.ui.workbench import Workbench
from nss_app.services import planar
from tempfile import TemporaryDirectory

root=Path(__file__).resolve().parent
app=QApplication.instance() or QApplication([])
old=root.parent/"G4-70-BLANK"
cad=old/"bridge.dxf"
layout=json.loads((old/"bridge-43.json").read_bytes())
def wait(w):
    start=time.monotonic()
    while w.busy() and time.monotonic()-start<2400:
        app.processEvents()
        time.sleep(.02)
    assert not w.busy()
    print(w.status.text(),flush=True)

with TemporaryDirectory() as temp:
    w=Workbench()
    w.resize(1366,768)
    w.path=Path(temp)/"编辑.nssproj"
    w.import_path(cad)
    w.cards["A"].click()
    w.sizes[0].setValue(1200)
    w.sizes[1].setValue(1200)
    w.accept_layout([layout])
    w.show()
    app.processEvents()
    for k in (44,45):
        before=w.layouts
        from blank_partition import graph_signature,ensure_change
        if k==44:
            w.apply_board(0,layout["locked_stones"][0],"blank",1,None)
            wait(w)
        else:
            fresh=json.loads((old/"ui-45.json").read_bytes())
            fresh["manual_edits"]=[*before[0]["manual_edits"],fresh["manual_edits"][-1]]
            w.board_ready(ensure_change(before[0],fresh))
        assert graph_signature(w.layouts[0])!=graph_signature(before[0])
        after=w.layouts
        assert after!=before and after[0]["blank_seed"]==k
        assert layout["faces"][0]==after[0]["faces"][0]
        assert before[0]["seams"]!=after[0]["seams"]
        w.restore(w.commands.undo)
        assert w.layouts==before
        w.restore(w.commands.redo)
        assert w.layouts==after
        assert w.persist()
        again=Workbench()
        again.open_path(w.path)
        assert again.layouts==after
        again.close()
        report=planar.export_plan(w.raw,after,root/f"ui-{k}.dxf")
        (root/f"ui-{k}.json").write_text(json.dumps(after[0]))
        (root/f"readback-{k}.json").write_text(json.dumps(report))
        d=report["regions"][0]
        assert d["holes"]==2 and d["closure_error_mm2"]==d["coverage_error_mm2"]==0
        print(k,"undo redo reopen DXF OK",d,flush=True)
    w.close()
