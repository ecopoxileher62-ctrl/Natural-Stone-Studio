from pathlib import Path
import json,time
from PySide6.QtWidgets import QApplication
from nss_app.ui.workbench import Workbench
from nss_app.services import planar
root=Path(__file__).resolve().parent
app=QApplication([])
w=Workbench()
w.root=root/"repeat"
w.root.mkdir(exist_ok=True)
w.path=w.root/"trial.nssproj"
w.show()
app.processEvents()
w.import_path(Path("application/fixtures/two_small_regions.dxf").resolve())
assert len(w.boundaries)==2
w.cards["C"].click()
w.sizes[0].setValue(1800)
w.sizes[1].setValue(1200)
from unittest.mock import patch
from nss_app.ui.workbench import RegionManager
planar.engine_path()
import multi_outer_source
orig=multi_outer_source.build_region_native_view
first=w.boundaries[0]["entity_handles"]
def rejected(raw,handles):
    if handles==first:
        raise ValueError("注入第一区边界读取失败")
    return orig(raw,handles)
def wait():
    deadline=time.monotonic()+160
    while w.busy() and time.monotonic()<deadline:
        app.processEvents()
        time.sleep(.02)
    print(w.status.text(),w.generation_failures(),len(w.layouts),flush=True)
    assert not w.busy()
with patch.object(multi_outer_source,"build_region_native_view",side_effect=rejected):
    w.start()
    wait()
assert len(w.layouts)==1 and w.layouts[0]["request"]["region"]==2 and w.region.currentIndex()==1
assert w.persist()
path=w.path
w.close()
w=Workbench()
w.root=root/"repeat"
assert w.open_path(path)
w.show()
app.processEvents()
before=w.layouts[0]
dlg=RegionManager(w)
dlg.show()
app.processEvents()
assert dlg.selected()==(1,) and dlg.retry_region.currentData()==1
dlg.grab().save(str(root/"failure.png"))
dlg.precheck.click()
assert "预检" in dlg.retry_info.text()
dlg.retry_one()
wait()
assert len(w.layouts)==2 and w.layouts[1]==before and not w.generation_failures()
old=w.layouts
with patch.object(multi_outer_source,"build_region_native_view",side_effect=rejected):
    w.start(selected=[1,2])
    wait()
assert w.layouts[0]==old[0] and w.layouts[1]!=old[1] and w.generation_failures()
# Apply changes to the second region only. Region 1 was checked too
# but had unchanged settings and its previous failure must survive.
w.settings()["2"]=dict(w.settings()["all"],joint_mode="equal",joint_mm=2,joint_max_mm=2)
w.start(selected=[1,2],changed_only=True)
wait()
assert w.run_ids=={2} and w.layouts[1]["request"]["joint_mm"]==2
assert w.layouts[0]==old[0] and "1" in w.generation_failures()
assert w.persist()
w.close()
w=Workbench()
w.root=root/"repeat"
assert w.open_path(path)
w.show()
app.processEvents()
assert "1" in w.generation_failures()
other=w.layouts[1]
w.start(selected=[1])
wait()
assert not w.generation_failures() and w.layouts[1]==other
assert w.persist()
report=planar.export_plan(w.raw,w.layouts,root/"out.dxf")
(root/"result.json").write_text(json.dumps(report,indent=2))
assert all(d["closure_error_mm2"]==d["coverage_error_mm2"]==0 for d in report["regions"])
print("PASS",report["regions"])
w.close()
