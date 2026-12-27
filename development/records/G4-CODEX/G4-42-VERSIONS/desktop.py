import os
os.environ["QT_QPA_PLATFORM"]="offscreen"
from pathlib import Path
from unittest.mock import patch
import json
from PySide6.QtWidgets import QApplication,QFileDialog,QMessageBox
from PySide6.QtGui import QFontDatabase
from nss_app.ui.workbench import Workbench
here=Path(__file__).resolve().parent
data=here.parent/"G4-28-CONTROLS"
app=QApplication([])
for font in ("msyh.ttc","arial.ttf"):
    QFontDatabase.addApplicationFont("C:/Windows/Fonts/"+font)
w=Workbench()
w.resize(1366,700)
w.show()
def settle():
    for _ in range(4):
        app.processEvents()
settle()
w.path=here/"versions.nssproj"
w.import_path(data/"small/input.dxf")
for case in ("small","large"):
    w.accept_layout([json.loads((data/case/"1/layout.json").read_bytes())])
assert w.persist()
with patch.object(QFileDialog,"getOpenFileName",return_value=(str(w.path),"")):
    w.open_file()
w.compare.setCurrentIndex(1)
settle()
assert w.other.isVisible() and w.canvas.width()>350 and w.other.width()>350
assert w.layouts[0]["request"]["stone_scale"]=="large"
w.reuse.click()
assert w.settings()["all"]["stone_scale"]=="large"
assert w.settings()["all"]["joint_mode"]=="equal"
print(w.width(),w.height(),w.primary_title.text(),w.other_title.text())
w.grab().save(str(here/"compare.png"))
with patch.object(QMessageBox,"question",return_value=QMessageBox.Yes), patch.object(QFileDialog,"getSaveFileName",return_value=(str(here/"main.dxf"),"")):
    w.export_file()
print(w.status.text())
assert (here/"main.dxf").is_file()
w.history.setCurrentIndex(1)
w.reuse.click()
assert w.settings()["all"]["joint_mode"]=="variable"
w.restore(w.commands.undo)
assert w.settings()["all"]["stone_scale"]=="large"
assert w.persist()
w.path=here/"regions.nssproj"
w.import_path(here.parents[3]/"application/fixtures/two_small_regions.dxf")
assert len(w.boundaries)==2
w.region.setCurrentIndex(2)
original=w.settings()["all"].copy()
with patch.object(QFileDialog,"getOpenFileName",return_value=(str(data/"preset.json"),"")):
    w.load_preset()
assert w.settings()["all"]==original and w.settings()["2"]["placement"]=="mixed"
assert w.region.currentIndex()==2 and w.widths[1].value()==8
print("Regional preset isolated",w.settings())
w.persist()
w.close()
if not (here/"actual/2/layout.json").exists():
    import subprocess,sys
    subprocess.run([sys.executable,str(here/"check_regions.py")],check=True)
w=Workbench()
w.show()
with patch.object(QFileDialog,"getOpenFileName",return_value=(str(here/"regions.nssproj"),"")):
    w.open_file()
original=w.settings()
preset=str(here/"regional.json")
with patch.object(QFileDialog,"getSaveFileName",return_value=(preset,"")):
    w.save_preset()
w.sizes[0].setValue(1800)
assert "2" not in w.settings()
with patch.object(QFileDialog,"getOpenFileName",return_value=(preset,"")):
    w.load_preset()
assert w.settings()==original
layouts=[json.loads((here/"actual"/str(n)/"layout.json").read_bytes()) for n in (1,2)]
w.accept_layout(layouts)
w.sizes[0].setValue(1500)
w.reuse.click()
assert w.settings()==original
print("Restored multi-region preset and version",w.primary_title.text())
w.persist()
w.path=here/"different.nssproj"
w.import_path(data/"small/input.dxf")
before=w.settings()
with patch.object(QFileDialog,"getOpenFileName",return_value=(preset,"")):
    w.load_preset()
assert w.settings()==before and "原图纸" in w.status.text()
print("Different CAD rejected")
w.persist()
w.close()
