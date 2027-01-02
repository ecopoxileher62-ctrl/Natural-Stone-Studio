import json,os
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from nss_app.ui.workbench import Workbench,RecentProjects
from nss_app.services import project_store,planar
app=QApplication([])
root=Path(__file__).resolve().parent
out=root/"恢复验证"
out.mkdir()
w=Workbench()
w.root=out
source=out/"五区.nssproj"
w.path=source
w.import_path(root/"input.dxf")
def load(mode):
    rows=json.loads((root/(mode+".json")).read_bytes())["rows"]
    configs={str(i+1):w.apply_config(d["request"]) for i,d in enumerate(rows)}
    configs["all"]=configs["1"].copy()
    w.project.workspace["settings"]=configs
    w.accept_layout(rows)
    return rows
base=load("tight")
assert w.persist()
saved=source.read_bytes()
replace=os.replace
def blocked(src,dst):
    if Path(dst)==source:
        raise PermissionError("simulated locked destination")
    replace(src,dst)
with patch.object(project_store.os,"replace",side_effect=blocked):
    intended=load("variable")
    assert not w.persist()
    print(w.status.text())
assert source.read_bytes()==saved
snapshots=list(out.glob("*.pending-*.writing.zip"))
assert snapshots
pinned=snapshots[-1].read_bytes()
later=load("equal")
assert w.persist()
assert snapshots[-1].read_bytes()==pinned
d=RecentProjects(w)
d.activate(d.entries.index((snapshots[-1],True)))
assert w.path!=source and w.layouts==intended
assert w.persist()
recovered=w.path
w.close()
for path,expected in [(source,later),(recovered,intended)]:
    view=Workbench()
    view.root=out
    assert view.open_path(path) and view.layouts==expected
    assert view.layouts[:4]==base[:4]
    report=planar.export_plan(view.raw,view.layouts,path.with_suffix(".dxf"))
    assert all(r["closure_error_mm2"]==r["coverage_error_mm2"]==0 for r in report["regions"])
    print(path.name,view.layouts[-1]["request"]["joint_mode"],report["faces"],"PASS")
    view.close()
