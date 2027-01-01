from batch import *
from copy import deepcopy
from PySide6.QtWidgets import QApplication
from nss_app.ui.workbench import Workbench
from PySide6.QtCore import Qt
app=QApplication([])
rows=json.loads((root/"batch.json").read_bytes())["layouts"]
assert len(rows)==5
out=root/"项目迁移"
out.mkdir(exist_ok=True)
def opened(path):
    w=Workbench()
    w.root=out
    w.setAttribute(Qt.WA_DontShowOnScreen)
    w.show()
    app.processEvents()
    if path.exists():
        assert w.open_path(path)
    else:
        w.path=path
    return w
path=out/"五区联调.nssproj"
w=opened(path)
w.import_path(cad)
configs={str(i+1):w.apply_config(d["request"]) for i,d in enumerate(rows)}
configs["all"]=configs["1"].copy()
w.project.workspace["settings"]=configs
w.accept_layout(rows)
w.batch_lock({1:[rows[0]["faces"][0]["number"]]},True)
base=deepcopy(w.layouts)
assert base[0]["locked_stones"]
settings=deepcopy(configs)
for i in (2,3,4,5):
    settings[str(i)].update(joint_mode="equal" if i%2 else "variable",joint_mm=3,joint_max_mm=3 if i%2 else 8)
errors={}
bad=deepcopy(settings)
bad["2"]["joint_max_mm"]=1
partial=planar.generate(raw,bad,out/"fail",43,print,region_ids=[2,3],previous=base,failures=errors,changed_only=True)
assert set(errors)=={2} and partial[1]==base[1] and partial[2]!=base[2]
final=planar.generate(raw,settings,out/"redo",43,print,region_ids=[2,4,5],previous=partial,changed_only=True)
assert final[0]==base[0] and final[2]==partial[2]
for before,after in zip(base,final):
    assert before["seams"]==after["seams"]
    assert [f["ring"] for f in before["faces"]]==[f["ring"] for f in after["faces"]]
w.project.workspace["settings"]=settings
w.accept_layout(final)
assert w.persist()
w.close()
again=opened(path)
assert again.layouts==final
report=planar.export_plan(again.raw,again.layouts,out/"完整平面.dxf")
assert len(report["regions"])==5 and sum(r["holes"] for r in report["regions"])==2
assert all(r["closure_error_mm2"]==r["coverage_error_mm2"]==0 for r in report["regions"])
(out/"report.json").write_text(json.dumps(dict(audit=report,expected_failure=errors,grade=[r["grade_distribution"]["passed"] for r in final]),indent=2))
print("PASS",report,flush=True)
again.close()
