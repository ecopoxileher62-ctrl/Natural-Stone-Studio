from pathlib import Path
from copy import deepcopy
from unittest.mock import patch
from PySide6.QtWidgets import QApplication,QFileDialog,QInputDialog
from nss_app.ui.workbench import Workbench,PresetLibrary
from nss_app.ui.main_window import install_chinese_font
from nss_app.services import planar
import json
app=QApplication([])
install_chinese_font(app)
app.setStyle("Fusion")
root=Path(__file__).resolve().parent
w=Workbench()
w.resize(1366,720)
w.show()
def open_file(path):
    with patch.object(QFileDialog,"getOpenFileName",return_value=(str(path),"")):
        w.open_file()
def save(name):
    d=PresetLibrary(w)
    with patch.object(QInputDialog,"getText",return_value=(name,True)):
        d.save(False)
    assert name in d.presets(),d.message.text()
    d.reject()
def activate(name):
    d=PresetLibrary(w)
    d.names.setCurrentText(name)
    d.use.click()
    assert d.result()==1,d.message.text()
open_file(root.parent/"G4-49-WORKBENCH"/"nanjing.nssproj")
w.path=root/"switch.nssproj"
initial=deepcopy(w.layouts)
assert len(initial)==25
old=w.raw
for i,(key,(path,digest)) in enumerate(planar.references().items(),1):
    w.pick_region(i)
    w.cards[key].click()
    with patch.object(QFileDialog,"getOpenFileName",return_value=(str(path),"")):
        w.custom()
    assert w.library.currentData()==digest
    w.stone_scale.setCurrentIndex(i%3)
    w.area_mix.setCurrentIndex(i%4)
    w.placement.setCurrentIndex(i%2)
    w.fidelity.setCurrentIndex(i%3)
    w.joint.setCurrentIndex(i%3)
    save(key+" · 原图")
w.pick_region(0)
save("南京分区")
saved=w.snapshot_preset()
assert len(saved["settings"])==6
with patch.object(QFileDialog,"getSaveFileName",return_value=(str(root/"regions.json"),"")):
    w.save_preset()
assert w.persist()
w.new()
open_file(root/"switch.nssproj")
assert old!=w.raw and saved["cad"]==w.cad_digest()
print("raw CAD verified despite changed DXF metadata")
w.pick_region(8)
for i,key in enumerate("ABCDE",1):
    activate(key+" · 原图")
    expected=saved["settings"][str(i)]
    assert w.snapshot_preset()==expected
    assert w.library.currentData()==expected["custom_sha"] and w.cards[key].isChecked()
    assert w.layouts==initial
    print(key,w.stone_scale.currentData(),w.area_mix.currentData(),w.placement.currentData(),w.fidelity.currentData(),w.joint.currentData())
d=PresetLibrary(w)
d.names.setCurrentText("E · 原图")
d.show()
app.processEvents()
d.grab().save(str(root/"library.png"))
d.reject()
w.pick_region(0)
activate("南京分区")
assert w.snapshot_preset()==saved and w.layouts==initial
w.restore(w.commands.undo)
assert "8" in w.settings()
w.restore(w.commands.redo)
assert w.snapshot_preset()==saved
w.persist()
w.new()
w.path=root/"import.nssproj"
w.import_path(root.parent/"G4-48-NJ"/"南京大区碎拼.dxf")
with patch.object(QFileDialog,"getOpenFileName",return_value=(str(root/"regions.json"),"")):
    w.load_preset()
assert w.snapshot_preset()==saved and w.library.count()==6,w.status.text()
print("25 layouts unchanged, undo/redo and fresh import with 5 original references passed")
w.persist()
w.close()
