from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication,QFileDialog,QInputDialog
from nss_app.ui.workbench import Workbench,RegionManager,PresetLibrary
from nss_app.services import planar
from hashlib import sha256
import time,json
root=Path(__file__).resolve().parent
app=QApplication([])
w=Workbench()
with patch.object(QFileDialog,"getOpenFileName",return_value=(str(root.parent/"G4-49-WORKBENCH/nanjing.nssproj"),"")):
    w.open_file()
w.path=root/"nanjing.nssproj"
def hashes():
    return [sha256(json.dumps(item,sort_keys=True).encode()).hexdigest() for item in w.layouts]
before=hashes()
assert len(before)==25
w.pick_region(8)
d=PresetLibrary(w)
with patch.object(QFileDialog,"getOpenFileName",return_value=(str(root.parent/"G4-52-BATCH/batch.nssproj"),"")),patch.object(QInputDialog,"getItem",return_value=("C标准",True)):
    d.import_project()
assert d.names.currentText()=="C标准"
d.use.click()
assert w.settings()["8"]["style"]=="C"
d=RegionManager(w)
assert d.selected()==(8,)
d.update_selected.click()
start=time.monotonic()
while w.busy():
    app.processEvents()
    time.sleep(.03)
    assert time.monotonic()-start<1100
print(w.status.text())
after=hashes()
assert [i+1 for i,(a,b) in enumerate(zip(before,after,strict=True)) if a!=b]==[8]
assert w.layouts[7]["request"]["style"]=="C"
report=planar.export_plan(w.raw,w.layouts,root/"nj-local.dxf")
assert len(report["regions"])==25
print("nj local",report["faces"],report["seams"],sum(r["closure_error_mm2"] for r in report["regions"]))
w.history.setCurrentIndex(1)
w.rollback.click()
assert hashes()==before and w.compare.currentIndex()==2
assert w.persist()
(root/"nj-verify.json").write_text(json.dumps(dict(original=before,local=after,restored=hashes(),readback=report),indent=2,ensure_ascii=False),encoding="utf8")
print("Nanjing 24 untouched + 25 restored")
w.close()
