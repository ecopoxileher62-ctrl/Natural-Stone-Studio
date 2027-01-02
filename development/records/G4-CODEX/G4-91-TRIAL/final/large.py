"""Run send and receive in separate Windows processes."""
import os,sys,shutil,time,json,hashlib
from pathlib import Path
from unittest.mock import patch
root=Path(__file__).resolve().parent
import ctypes
sys.stdout=sys.stderr=open(root/"large.log","w",encoding="utf8",buffering=1)
assert sys.flags.isolated and not ctypes.windll.shell32.IsUserAnAdmin()
print(sys.executable,sys.flags.isolated,"standard user")

from PySide6.QtWidgets import QApplication,QInputDialog
from nss_app.ui.workbench import Workbench,RegionManager
from nss_app.services import transfer,planar
from nss_app.ui.main_window import install_chinese_font
app=QApplication([])
install_chinese_font(app)
app.setStyle("Fusion")
stage="receive"
out=root/"南京 25 区"
out.mkdir(exist_ok=True)
dest=out/"接收端 & 移交"/"南京 25 区.nssproj"
def open_app(path):
    w=Workbench()
    w.root=out/stage
    w.root.mkdir(exist_ok=True)
    assert w.open_path(path),w.status.text()
    from PySide6.QtCore import Qt
    w.setAttribute(Qt.WA_DontShowOnScreen)
    w.resize(1366,720)
    w.show()
    app.processEvents()
    assert len(w.layouts)==25
    return w
def wait():
    until=time.monotonic()+150
    while w.busy() and time.monotonic()<until:
        app.processEvents()
        time.sleep(.02)
    print(w.status.text(),flush=True)
    assert not w.busy() and not w.generation_failures()
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
def hashes():
    return [digest(d) for d in w.layouts]
def geometry():
    return [digest([d["seams"],[f["ring"] for f in d["faces"]]]) for d in w.layouts]
def group(dlg,name):
    with patch.object(QInputDialog,"getText",return_value=(name,True)):
        dlg.save_group()
    assert dlg.groups.currentText()==name
def setup(ids, mode, low, high):
    for i in ids:
        w.settings()[str(i)].update(joint_mode=mode,joint_mm=low,joint_max_mm=high)
    dlg=RegionManager(w)
    dlg.select(ids)
    dlg.update_selected.click()

ids=[i for i in range(1,23) if i not in (1,4)]
if stage=="receive":
    dest.parent.mkdir(exist_ok=True)
    shutil.copyfile(root.parent.parent/"G4-90-GROUPS/second/original.nssproj",dest)
    shutil.copyfile(root.parent.parent/"G4-90-GROUPS/second/before.json",out/"before.json")
    assert Path(planar.__file__).resolve().is_relative_to(Path(sys.executable).resolve().parents[1])
    print(planar.__file__)
    print(sys.executable,sys.version,flush=True)
    w=open_app(dest)
    before=json.loads((out/"before.json").read_bytes())
    original=before["hashes"]
    assert hashes()==original
    dlg=RegionManager(w)
    dlg.show()
    app.processEvents()
    dlg.grab().save(str(out/"resume.png"))
    dlg.groups.setCurrentText("主铺装")
    dlg.pick_group.click()
    assert list(dlg.selected())==ids
    completed=w.interrupted_batch()["completed"]
    dlg.resume_button.click()
    wait()
    assert not w.interrupted_batch()
    first=hashes()
    assert all(w.layouts[int(i)-1]==d for i,d in completed.items())
    dlg=RegionManager(w)
    dlg.groups.setCurrentText("间隔分区")
    dlg.pick_group.click()
    second_ids=list(dlg.selected())
    dlg.reject()
    assert second_ids==ids[::2]
    setup(second_ids,"variable",1,2)
    wait()
    second=hashes()
    assert [i+1 for i,(a,b) in enumerate(zip(first,second)) if a!=b]==second_ids
    w.restore(w.commands.undo)
    assert hashes()==first
    w.restore(w.commands.redo)
    assert hashes()==second
    w.path=out/"batch.nssproj"
    assert w.persist()
    w.close()
    w=open_app(out/"batch.nssproj")
    assert hashes()==second and geometry()==before["geometry"]
    assert [i+1 for i,(a,b) in enumerate(zip(original,second)) if a!=b]==ids
    report=planar.export_plan(w.raw,w.layouts,out/"plan.dxf")
    assert len(report["regions"])==25
    assert all(r["closure_error_mm2"]==r["coverage_error_mm2"]==0 for r in report["regions"])
    (out/"audit.json").write_text(json.dumps(dict(first=first,second=second,report=report),indent=2))
    print("PASS",report["faces"],flush=True)
w.close()
