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
    second=layout["faces"][95]
    w.apply_board(0,second["number"],"lock",0,None)
    original=w.layouts
    w.apply_board(0,"R1-M04","partition",1,None)
    wait(w)
    changed=w.layouts
    assert changed!=original
    assert changed[1]==other and changed[0]["faces"][3]==layout["faces"][3]
    from shapely.geometry import Polygon
    new=[Polygon(f["ring"]) for f in changed[0]["faces"]]
    same=[f["number"] for f in layout["faces"] if any(Polygon(f["ring"]).equals(n) for n in new)]
    print("unchanged",same,"moved",changed[0]["moved_nodes"],flush=True)
    assert same==["R1-M04",second["number"]] and second in changed[0]["faces"]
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
