from pathlib import Path
import time,json
from PySide6.QtWidgets import QApplication
from nss_app.ui.workbench import Workbench
from nss_app.services import planar
root=Path(__file__).resolve().parent
src=root/'ui/多图层.nssproj'
raw=src.read_bytes()
app=QApplication([])
w=Workbench()
w.root=root/'retry'
assert w.open_path(src),w.status.text()
print(w.status.text())
assert w.path!=src and set(w.generation_failures())=={'1','3'}
before=w.layouts
w.settings()['3'].update(joint_mode="equal",joint_mm=4,joint_max_mm=4)
w.start(selected=[3],changed_only=True)
end=time.monotonic()+60
while w.busy() and time.monotonic()<end:
    app.processEvents()
    time.sleep(.02)
assert not w.busy()
assert set(w.generation_failures())=={'1'} and w.layouts[:2]==before[:2]
assert w.layouts[2]['seams']==before[2]['seams'] and w.layouts[2]['request']['joint_mm']==4
assert w.persist() and w.open_path(w.path)
assert raw==src.read_bytes()
report=planar.export_plan(w.raw,w.layouts,root/'retry.dxf')
assert all(r['closure_error_mm2']==r['coverage_error_mm2']==0 for r in report['regions'])
print(report)
w.close()
print("PASS")
