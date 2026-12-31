import json, time, hashlib, sys, shutil
from pathlib import Path
from PySide6.QtWidgets import QApplication
from nss_app.ui.workbench import Workbench, RegionManager
from nss_app.services import planar

base=Path(__file__).resolve().parent
old=base.parent/"G4-88-BATCH"
out=base/sys.argv[1]
out.mkdir(exist_ok=True)
app=QApplication([])
def wait():
    end=time.monotonic()+300
    while w.busy() and time.monotonic()<end:
        app.processEvents()
        time.sleep(.02)
    print(w.status.text(),flush=True)
    assert not w.busy()
def digest(rows):
    return [hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest() for x in rows]
def reopen():
    global w
    assert w.persist()
    w.close()
    w=Workbench()
    w.root=out
    assert w.open_path(path)
    w.show()
    app.processEvents()
w=Workbench()
w.root=out
path=out/"多区恢复.nssproj"
w.path=path
w.show()
w.import_path(base/"sample/source.dxf")
data=json.loads((base/"faster/1/layout.json").read_bytes())
w.project.workspace["settings"]={"all":w.apply_config(data["request"])}
w.accept_layout([data])
reopen()
for mode,low,high in [("equal",5,5),("variable",3,6)]:
    w.joint.setCurrentIndex(w.joint.findData(mode))
    w.widths[0].setValue(low)
    w.widths[1].setValue(high)
    print(w.generate.text(),flush=True)
    assert "保留排板" in w.generate.text()
    start=time.monotonic()
    w.generate.click()
    wait()
    print(time.monotonic()-start)
    reopen()
    row=w.layouts[0]
    assert row["seams"]==data["seams"] and row["request"]["joint_mode"]==mode
    assert row["request"]["seed"]==data["request"]["seed"]
    print(planar.export_plan(w.raw,w.layouts,out/(mode+".dxf"))["regions"])
w.close()
