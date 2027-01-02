import json, time, hashlib, sys, shutil
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
from nss_app.ui.workbench import Workbench, RegionManager
from nss_app.services import planar

base=Path(__file__).resolve().parent
old=base.parent.parent/"G4-88-BATCH"
import ctypes
sys.stdout=sys.stderr=open(base/"resume.log","w",encoding="utf-8",buffering=1)
assert not ctypes.windll.shell32.IsUserAnAdmin() and sys.flags.isolated
print(sys.executable, "non-admin")
out=base/"连续编辑"
out.mkdir()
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
    w.setAttribute(Qt.WA_DontShowOnScreen);w.show()
    app.processEvents()
w=Workbench()
w.root=out
path=out/"多区恢复.nssproj"
w.path=path
w.setAttribute(Qt.WA_DontShowOnScreen);w.show()
w.import_path(old/"mixed.dxf")
rows=json.loads((old/"batch.json").read_bytes())["layouts"]
rows[0]=json.loads((old/"refit.json").read_bytes())[0]
configs={str(i+1):w.apply_config(d["request"]) for i,d in enumerate(rows)}
configs["all"]=configs["1"].copy()
w.project.workspace["settings"]=configs
w.accept_layout(rows)
app.processEvents()
assert w.layouts==rows
w.batch_lock({i:[f["number"] for f in rows[i-1]["faces"][:2]] for i in (1,4)},True)
locked=w.history.currentData()
original=digest(w.layouts)
assert all(len(w.layouts[i]["locked_stones"])==2 for i in (0,3))
w.save_plan("带锁原版")
w.settings()["5"].update(joint_mode="equal",joint_mm=2,joint_max_mm=2)
w.settings()["2"].update(joint_mode="variable",joint_mm=2,joint_max_mm=4)
w.settings()["3"].update(stone_scale="standard")
w.project.workspace["next_seed"]=43
w.start(selected=[1,5,2,3,4],changed_only=True)
assert w.busy(),w.status.text()
end=time.monotonic()+30
while w.busy() and len(w.interrupted_batch()["completed"])<2 and time.monotonic()<end:
    app.processEvents()
    time.sleep(.02)
assert w.busy(),w.status.text()
w.start()
wait()
assert original==digest(w.layouts)
shutil.copyfile(path,out/"interrupted.nssproj")
reopen()
batch=w.interrupted_batch()
print(batch["ids"],batch["completed"].keys(),flush=True)
assert set(batch["completed"])=={"2","5"}
assert original==digest(w.layouts)
w.settings()["3"]["stone_scale"]="small"
w.start(resume=True)
assert not w.busy() and w.interrupted_batch()
w.settings()["3"]["stone_scale"]="standard"
dlg=RegionManager(w)
dlg.show()
app.processEvents()
dlg.grab().save(str(out/"resume.png"))
dlg.resume_button.click()
wait()
assert not w.generation_failures() and not w.interrupted_batch()
after=digest(w.layouts)
assert [i+1 for i,(a,c) in enumerate(zip(original,after)) if a!=c]==[2,3,5]
assert w.layouts[1]==batch["completed"]["2"] and w.layouts[4]==batch["completed"]["5"]
result=w.history.currentData()
w.save_plan("调缝和重排")
reopen()
assert after==digest(w.layouts)
w.activate_plan("带锁原版")
assert original==digest(w.layouts)
w.combine_sources(locked,{2:result,5:result})
combined=digest(w.layouts)
assert combined==[after[0],after[1],original[2],after[3],after[4]]
w.restore(w.commands.undo)
assert original==digest(w.layouts)
w.restore(w.commands.redo)
assert combined==digest(w.layouts)
w.history.setCurrentIndex(w.history.findData(locked))
w.restore_version()
assert original==digest(w.layouts)
w.activate_plan("调缝和重排")
reopen()
assert after==digest(w.layouts)
audit=planar.export_plan(w.raw,w.layouts,out/"final.dxf")
assert len(audit["regions"])==5 and sum(r["holes"] for r in audit["regions"])==2
assert all(r["closure_error_mm2"]==r["coverage_error_mm2"]==0 for r in audit["regions"])
(out/"result.json").write_text(json.dumps(dict(original=original,after=after,combined=combined,audit=audit,
    grade=[d["grade_distribution"]["passed"] for d in w.layouts]),indent=2))
print("PASS",flush=True)
w.close()
