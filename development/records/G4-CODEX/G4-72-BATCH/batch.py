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
    import ezdxf
    from paving_controls import apply_joints
    doc=ezdxf.readfile(cad)
    model=doc.modelspace()
    for item in list(model):
        model.add_entity(item.copy().translate(16000,0,0))
    old=root.parent/"G4-70-BLANK"
    cad=root/"two.dxf"
    doc.saveas(cad)
    other=json.loads(json.dumps(layout))
    other["request"]["region"]=2
    other["locked_stones"]=[]
    other["origin"][0]+=16000
    for f in other["faces"]:
        f["number"]=f["number"].replace("R1-","R2-")
        for pt in f["ring"]:
            pt[0]+=16000
    for line in other["seams"]+[other["blank_domain"]["shell"]]+other["blank_domain"]["holes"]:
        for pt in line:
            pt[0]+=16000
    other.update(apply_joints(other["faces"],other["seams"],other["request"],other["joint_slots"]))
    other=json.loads(json.dumps(other))
    other["locked_stones"]=[f["number"] for f in other["faces"]]
    w.import_path(cad)
    w.cards["A"].click()
    w.sizes[0].setValue(1200)
    w.sizes[1].setValue(1200)
    w.accept_layout([layout,other])
    w.show()
    app.processEvents()
    before=w.layouts
    from nss_app.ui.workbench import RegionManager
    manager=RegionManager(w)
    manager.select([1,2])
    manager.repack.click()
    wait(w)
    print("status",w.status.text())
    fresh=w.layouts[0]
    assert fresh!=layout and fresh["faces"][0]==layout["faces"][0]
    assert w.layouts[1]==other
    assert w.project.workspace["pending_batch"]["ids"]==[2]
    w.restore(w.commands.undo)
    assert w.layouts==before
    w.restore(w.commands.redo)
    assert w.layouts==[fresh,other]
    assert w.persist()
    again=Workbench()
    again.open_path(w.path)
    assert again.layouts==[fresh,other]
    retry=RegionManager(again)
    print("retry",retry.selected(),retry.retry_info.text())
    assert retry.selected()==(2,)
    retry.repack.click()
    wait(again)
    assert again.layouts==[fresh,other]
    report=planar.export_plan(again.raw,again.layouts,root/"two-out.dxf")
    (root/"two-report.json").write_text(json.dumps(report))
    print("region 2 unchanged, undo redo reopen OK",report["regions"])
    assert len(report["regions"])==2 and all(d["holes"]==2 and d["closure_error_mm2"]==0 for d in report["regions"])
    again.close()
    w.close()

