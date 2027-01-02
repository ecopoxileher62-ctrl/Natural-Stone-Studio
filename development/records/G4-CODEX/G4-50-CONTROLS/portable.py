from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication,QFileDialog
from nss_app.ui.workbench import Workbench,RegionManager
from nss_app.services import planar
import time,json
app=QApplication([])
root=Path(__file__).resolve().parent
w=Workbench()
w.path=root/"source.nssproj"
image,digest=planar.references()["A"]
with patch.object(QFileDialog,"getOpenFileName",return_value=(str(image),"")):
    w.custom()
for widget, key in [(w.fidelity,"close"),(w.placement,"mixed"),(w.stone_scale,"large"),(w.area_mix,"more_large"),(w.joint,"equal")]:
    widget.setCurrentIndex(widget.findData(key))
for spin,v in zip(w.sizes,(1800,1200)):
    spin.setValue(v)
    w.edit()
preset=root/"custom.json"
with patch.object(QFileDialog,"getSaveFileName",return_value=(str(preset),"")):
    w.save_preset()
print(w.status.text())
w.new()
w.path=root/"portable.nssproj"
w.import_path(root.parent/"G4-48-NJ"/"南京大区碎拼.dxf")
w.pick_region(8)
with patch.object(QFileDialog,"getOpenFileName",return_value=(str(preset),"")):
    w.load_preset()
print(w.status.text(),w.settings()["8"])
assert w.library.currentData()==digest
d=RegionManager(w)
d.update_selected.click()
while w.busy():
    app.processEvents()
    time.sleep(.03)
print(w.status.text())
assert len(w.layouts)==1
r=w.layouts[0]["request"]
assert r["region"]==8 and r["custom_sha"]==digest and planar.design_controls(r)==planar.design_controls(w.settings()["8"])
print(len(w.layouts[0]["faces"]), set(w.layouts[0]["joint_widths_mm"]))
assert w.persist()
w.close()
