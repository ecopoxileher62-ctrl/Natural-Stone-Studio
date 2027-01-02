import shutil,json
from pathlib import Path
from PySide6.QtWidgets import QApplication
from nss_app.ui.workbench import Workbench,RegionManager

root=Path(__file__).resolve().parent
target=root/"switch.nssproj"
shutil.copyfile(root/"run2/interrupted.nssproj",target)
app=QApplication([])
w=Workbench()
w.root=root
assert w.open_path(target)
w.show()
app.processEvents()
before=w.layouts
key=w.history.currentData()
batch=w.interrupted_batch()
assert batch and len(batch["completed"])==2
w.history.setCurrentIndex(1)
assert not w.interrupted_batch()
unlocked=w.history.currentData()
w.history.setCurrentIndex(w.history.findData(key))
assert w.interrupted_batch()==batch
try:
    w.combine_sources(key,{1:unlocked})
except ValueError as exc:
    print(exc)
    assert "锁定" in str(exc)
else:
    raise AssertionError("lock conflict")
assert w.layouts==before and w.interrupted_batch()==batch
w.project.workspace.setdefault("generation_errors",{})[key]={"3":"test-A","2":"test-B"}
w.project.workspace["generation_errors"][unlocked]={"2":"test-C"}
w.combine_sources(key,{2:unlocked})
assert w.generation_failures()=={"3":"test-A","2":"test-C"}
w.history.setCurrentIndex(w.history.findData(key))
w.restore_version()
assert w.generation_failures()=={"3":"test-A","2":"test-B"}
assert w.persist()
w.close()
print("PASS")
