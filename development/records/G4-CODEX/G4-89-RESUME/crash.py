"""Terminate only this isolated test application after one durable region."""
import os,sys,shutil,json,time
from pathlib import Path
from PySide6.QtWidgets import QApplication
from nss_app.ui.workbench import Workbench,RegionManager
from nss_app.services import transfer,planar

class ExitAfterSave(Workbench):
    def checkpoint_region(self,i,row):
        super().checkpoint_region(i,row)
        if not self.checkpoint_failed and len(self.interrupted_batch()["completed"])==1:
            print("EXIT after saving",i,flush=True)
            os._exit(73)

app=QApplication([])
root=Path(__file__).resolve().parent/"exit"
root.mkdir(exist_ok=True)
path=root/"test.nssproj"
if sys.argv[1]=="exit":
    shutil.copyfile(root.parent/"run2/多区恢复.nssproj",path)
    w=ExitAfterSave()
else:
    w=Workbench()
w.root=root
assert w.open_path(path)
w.show()
app.processEvents()
if sys.argv[1]=="exit":
    for i in ("2","5"):
        w.settings()[i].update(joint_mode="tight",joint_mm=0,joint_max_mm=0)
    w.start(selected=[2,5],changed_only=True)
else:
    target=root/"迁移 & 恢复"/"跨版本.nssproj"
    report=transfer.write_copy(w.project,w.assets,target,w.path,w.styles)
    w.close()
    w=Workbench()
    w.root=root
    assert w.open_path(target)
    w.show()
    app.processEvents()
    old=w.layouts
    batch=w.interrupted_batch()
    assert list(batch["completed"])==["2"]
    w.settings()["2"]["joint_mm"]=9
    dlg=RegionManager(w)
    from PySide6.QtWidgets import QPushButton
    next(x for x in dlg.findChildren(QPushButton) if x.text()=="恢复上次批次参数").click()
    assert w.settings()["2"]["joint_mm"]==0
    dlg.resume_button.click()
end=time.monotonic()+30
while w.busy() and time.monotonic()<end:
    app.processEvents()
    time.sleep(.02)
assert sys.argv[1]!="exit" and not w.busy() and not w.interrupted_batch()
assert not w.generation_failures()
assert w.layouts[1]==batch["completed"]["2"]
assert [i+1 for i,(a,b) in enumerate(zip(old,w.layouts)) if a!=b]==[2,5]
assert w.persist()
report["audit"]=planar.export_plan(w.raw,w.layouts,root/"restored.dxf")
assert len(report["audit"]["regions"])==5
assert all(r["closure_error_mm2"]==r["coverage_error_mm2"]==0 for r in report["audit"]["regions"])
(root/"result.json").write_text(json.dumps(report,indent=2))
print("PASS")
w.close()
