from pathlib import Path
import json,time
from PySide6.QtWidgets import QApplication
from nss_app.ui.workbench import Workbench
from nss_app.services import planar
root=Path(__file__).resolve().parent
app=QApplication([])
w=Workbench()
w.root=root/"fresh"
w.root.mkdir(exist_ok=True)
w.path=w.root/"trial.nssproj"
w.show()
app.processEvents()
w.import_path(Path("application/fixtures/two_small_regions.dxf").resolve())
assert len(w.boundaries)==2
w.cards["C"].click()
w.sizes[0].setValue(1800)
w.sizes[1].setValue(1200)
w.start(selected=[1,2])
def wait():
    t=time.monotonic()
    while w.busy() and time.monotonic()-t<180:
        app.processEvents()
        time.sleep(.02)
    print(w.status.text(),len(w.layouts),flush=True)
    assert not w.busy() and len(w.layouts)==2
wait()
before=w.layouts
w.start(selected=[2])
wait()
assert w.layouts[0]==before[0]
assert w.persist()
again=Workbench()
again.root=w.root
assert again.open_path(w.path) and again.layouts==w.layouts
again.show()
app.processEvents()
again.grab().save(str(root/"fresh.png"))
report=planar.export_plan(again.raw,again.layouts,root/"fresh.dxf")
(root/"fresh.json").write_text(json.dumps(report,indent=2))
print(report["regions"])
again.close()
w.close()
