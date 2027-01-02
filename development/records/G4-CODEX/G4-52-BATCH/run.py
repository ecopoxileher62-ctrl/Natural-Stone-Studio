from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication,QFileDialog,QMessageBox,QInputDialog
from nss_app.ui.workbench import Workbench,RegionManager,PresetLibrary
from nss_app.ui.main_window import install_chinese_font
from nss_app.services import planar
from copy import deepcopy
from hashlib import sha256
import time,json,ezdxf
root=Path(__file__).resolve().parent
app=QApplication([])
install_chinese_font(app)
app.setStyle("Fusion")
w=Workbench()
w.resize(1366,720)
w.show()
def load(path):
    with patch.object(QFileDialog,"getOpenFileName",return_value=(str(path),"")):
        w.open_file()
    assert len(w.layouts)==25
    w.path=root/"batch.nssproj"
def wait():
    start=time.monotonic()
    while w.busy():
        app.processEvents()
        time.sleep(.02)
        assert time.monotonic()-start<1300
    print(w.status.text())
def choose(box,key):
    box.setCurrentIndex(box.findData(key))
    assert box.currentData()==key
def save(name):
    d=PresetLibrary(w)
    with patch.object(QInputDialog,"getText",return_value=(name,True)):
        d.save(False)
    assert name in d.presets()
    d.reject()
def fingerprint(v):
    return sha256(json.dumps(v,sort_keys=True).encode()).hexdigest()
load(root.parent/"G4-49-WORKBENCH"/"nanjing.nssproj")
before=deepcopy(w.layouts)
version=w.history.currentData()
count=w.history.count()
for i,name,mode in [(3,"等宽4","equal"),(6,"变化2至6","variable"),(8,"C标准","tight")]:
    w.pick_region(i)
    if i==8:
        w.cards["C"].click()
    choose(w.joint,mode)
    if i!=8:
        w.widths[0].setValue(4 if i==3 else 2)
        if i==6:
            w.widths[1].setValue(6)
    save(name)
    d=RegionManager(w)
    d.select((i,))
    d.reset.click()
    d.reject()
w.pick_region(0)
d=RegionManager(w)
for name,ids in [("等宽4",(3,25)),("变化2至6",(6,)),("C标准",(8,))]:
    d.select(ids)
    d.presets.setCurrentText(name)
    d.assign.click()
    print(name,ids,d.summary.text())
d.reject()
save("南京四区组合")
ids=(3,4,6,8,25)
d=RegionManager(w)
d.select(ids)
d.show()
app.processEvents()
d.grab().save(str(root/"combination.png"))
orig=planar.generate
finished=[]
def fault(raw,settings,out,seed,progress,*args,**kwargs):
    out.mkdir(parents=True,exist_ok=True)
    (out/"8").write_text("intentional I/O fault")
    def track(message):
        finished.append(message)
        progress(message)
    return orig(raw,settings,out,seed,track,*args,**kwargs)
with patch.object(planar,"generate",fault):
    d.update_selected.click()
    wait()
print(finished)
assert any("区域 6 保留排板" in m for m in finished)
assert w.layouts==before and w.history.count()==count and w.history.currentData()==version
assert w.generate.isEnabled() and w.export.isEnabled()
w.new()
load(root/"batch.nssproj")
assert w.layouts==before
d=RegionManager(w)
print("restored",d.selected(),d.summary.text())
assert d.selected()==ids
d.show()
app.processEvents()
d.grab().save(str(root/"retry.png"))
d.update_selected.click()
wait()
assert w.history.count()==count+1 and not w.project.workspace.get("pending_batch")
after=deepcopy(w.layouts)
assert after[7]["request"]["style"]=="C"
diff=[]
for i,(a,b) in enumerate(zip(before,after,strict=True),1):
    diff.append(dict(region=i,old=fingerprint(a),new=fingerprint(b)))
    if i not in (3,6,8,25):
        assert a==b
    elif i!=8:
        assert a["seams"]==b["seams"] and b["joint_widths_mm"]
        assert [f["ring"] for f in a["faces"]]==[f["ring"] for f in b["faces"]]
(root/"hashes.json").write_text(json.dumps(diff,indent=2))
assert w.persist()
w.new()
load(root/"batch.nssproj")
assert after==w.layouts
target=root/"plan.dxf"
export=planar.export_plan
def record(*args):
    report=export(*args)
    (root/"readback.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf8")
    return report
with patch.object(planar,"export_plan",record),patch.object(QMessageBox,"question",return_value=QMessageBox.Yes),patch.object(QFileDialog,"getSaveFileName",return_value=(str(target),"")):
    w.export_file()
print(w.status.text())
assert "回读通过" in w.status.text()
saved=sha256(target.read_bytes()).hexdigest()
bad=deepcopy(after)
bad[24]["seams"][0][0][0]+=2
try:
    export(w.raw,bad,target)
except ValueError as exc:
    print("blocked damaged export",str(exc))
else:
    raise AssertionError("bad plan accepted")
assert sha256(target.read_bytes()).hexdigest()==saved
print("saved DXF intact",saved)
w.close()
