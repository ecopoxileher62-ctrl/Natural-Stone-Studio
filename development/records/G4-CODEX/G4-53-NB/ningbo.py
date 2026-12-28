from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication,QFileDialog,QInputDialog
from nss_app.ui.workbench import Workbench,RegionManager,PresetLibrary
from nss_app.ui.main_window import install_chinese_font
from nss_app.services import planar
import time,json,hashlib
from copy import deepcopy
root=Path(__file__).resolve().parent
parent=root.parent
app=QApplication([])
install_chinese_font(app)
app.setStyle("Fusion")
w=Workbench()
w.resize(1366,720)
w.show()
def load(path):
    with patch.object(QFileDialog,"getOpenFileName",return_value=(str(path),"")):
        w.open_file()
def copy_from(project,name):
    d=PresetLibrary(w)
    def pick(*args):
        assert name in args[3]
        return name,True
    with patch.object(QFileDialog,"getOpenFileName",return_value=(str(parent/project),"")),patch.object(QInputDialog,"getItem",side_effect=pick):
        d.import_project()
    print(name,d.message.text())
    assert d.names.currentText()==name
    d.use.click()
    assert d.result()==1
def run(fault=False,changed=False):
    d=RegionManager(w)
    assert d.selected()==(1,)
    original=planar.generate
    def redirect(raw,settings,out,*args,**kw):
        if fault:
            out.mkdir(parents=True,exist_ok=True)
            (out/"1").write_text("injected IO fault")
        return original(raw,settings,out,*args,**kw)
    with patch.object(planar,"generate",redirect):
        (d.update_selected if changed else d.run).click()
        start=time.monotonic()
        while w.busy():
            app.processEvents()
            time.sleep(.04)
            assert time.monotonic()-start < 1700
    print(w.status.text())
def export(name):
    report=planar.export_plan(w.raw,w.layouts,root/(name+".dxf"))
    print(name,report)
    (root/(name+".json")).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    assert all(r["closure_error_mm2"]<=1e-5 for r in report["regions"])
w.path=root/"ningbo.nssproj"
field=parent/"G4-44-FIELD"
w.import_path(field/"宁波碎拼.dxf")
assert len(w.boundaries)==1
base=[json.loads((field/"宁波/1/layout.json").read_bytes())]
w.accept_layout(base)
w.reuse_version()
w.pick_region(1)
copy_from("G4-51-SWITCH/switch.nssproj","A · 原图")
assert w.library.currentData()==planar.references()["A"][1]
copy_from("G4-52-BATCH/batch.nssproj","南京四区组合 · 区域 3")
assert w.library.currentData() is None and w.settings()["1"]["joint_mm"]==4
assert w.layouts==base and len(w.boundaries)==1
run(True)
assert w.layouts==base and w.history.count()==2
w.new()
load(root/"ningbo.nssproj")
assert w.project.workspace["pending_batch"]["ids"]==[1]
run()
assert w.history.count()==3 and not w.project.workspace["pending_batch"]
generated=deepcopy(w.layouts)
assert set(generated[0]["joint_widths_mm"])=={4}
assert generated[0]["seams"]!=base[0]["seams"]
export("generated")
w.pick_region(1)
copy_from("G4-52-BATCH/batch.nssproj","变化2至6")
run(changed=True)
variable=deepcopy(w.layouts)
assert variable[0]["seams"]==generated[0]["seams"]
widths=variable[0]["joint_widths_mm"]
assert 2<=min(widths)<max(widths)<=6
print("variable",min(widths),max(widths))
export("variable")
seed=w.project.workspace["next_seed"]
w.history.setCurrentIndex(1)
w.rollback.click()
assert w.layouts==base and w.history.count()==5
assert w.project.workspace["next_seed"]==seed and w.compare.currentIndex()==3
assert w.settings()["all"]["joint_mode"]=="tight"
w.restore(w.commands.undo)
assert w.history.count()==4
w.restore(w.commands.redo)
assert w.history.count()==5 and w.layouts==base
assert w.persist()
w.new()
load(root/"ningbo.nssproj")
assert w.history.currentIndex()==4 and w.layouts==base and w.compare.currentIndex()==3
assert json.loads(w.assets[w.history.itemData(3)])==variable
assert json.loads(w.assets[w.history.itemData(2)])==generated
app.processEvents()
w.fit_views()
w.grab().save(str(root/"restore.png"))
print("rollback exact; undo redo reopen OK",w.size(),w.history.currentText())
export("restored")
w.close()
