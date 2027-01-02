from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication,QFileDialog
from nss_app.ui.workbench import Workbench,RegionManager
from nss_app.services import planar
from nss_app.ui.main_window import install_chinese_font
from copy import deepcopy
import time,json

app=QApplication([])
install_chinese_font(app)
root=Path(__file__).resolve().parent
w=Workbench()
w.resize(1366,720)
w.show()
def open_project(path):
    with patch.object(QFileDialog,"getOpenFileName",return_value=(str(path),"")):
        w.open_file()
    w.path=root/"changes.nssproj"
def set_value(box,value):
    index=box.findData(value)
    assert index>=0
    box.setCurrentIndex(index)
def run():
    d=RegionManager(w)
    d.select((3,4,6))
    d.update_selected.click()
    start=time.monotonic()
    while w.busy():
        app.processEvents()
        time.sleep(.02)
        assert time.monotonic()-start < 120
    print(w.status.text())

open_project(root.parent/"G4-49-WORKBENCH"/"nanjing.nssproj")
original=deepcopy(w.layouts)
assert len(original)==25
for region,mode in [(3,"equal"),(6,"variable")]:
    w.pick_region(region)
    set_value(w.joint,mode)
    w.widths[0].setValue(4 if region==3 else 2)
    if region==6:
        w.widths[1].setValue(6)
d=RegionManager(w)
d.select((3,4,6))
d.show()
app.processEvents()
d.grab().save(str(root/"changes.png"))
d.reject()
run()
from paving_controls import audit_joints
for a,b in zip(original,w.layouts,strict=True):
    i=b["request"]["region"]
    if i not in (3,6):
        assert a==b
        continue
    assert a["seams"]==b["seams"] and a["deviations"]==b["deviations"]
    assert [f["ring"] for f in a["faces"]]==[f["ring"] for f in b["faces"]]
    audit_joints(b)
    widths=b["joint_widths_mm"]
    print(i,len(widths),min(widths),max(widths),b["joint_area_mm2"])
    assert (set(widths)=={4} if i==3 else 2<=min(widths)<max(widths)<=6)
updated=deepcopy(w.layouts)
assert w.persist()
w.new()
open_project(root/"changes.nssproj")
assert w.layouts==updated
print("23 unchanged; saved and reopened all 25")
report=planar.export_plan(w.raw,w.layouts,root/"plan.dxf")
(root/"readback.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
w.path=root/"restored.nssproj"
for i in (3,6):
    w.pick_region(i)
    set_value(w.joint,"tight")
run()
assert w.layouts==original
print("tight restored exact original")
w.path=root/"restored.nssproj"
w.persist()
w.close()
