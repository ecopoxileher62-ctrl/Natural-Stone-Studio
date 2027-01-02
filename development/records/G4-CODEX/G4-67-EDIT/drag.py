from pathlib import Path
import json,time
from tempfile import TemporaryDirectory
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from shapely.geometry import LineString,Polygon
from nss_app.ui.workbench import Workbench
from nss_app.services import planar
root=Path(__file__).resolve().parent
app=QApplication([])
d=json.loads((root.parent/'G4-66-FIELD/field/C-1-1800-standard/1/layout.json').read_bytes())
expected=json.loads((root/'bend.json').read_bytes())
line=LineString(next(a for a,b in zip(d["seams"],expected["seams"]) if a!=b))
a,b=line.coords[0],line.coords[-1]
poly=Polygon(d["faces"][4]["ring"])
normal=complex(a[1]-b[1],b[0]-a[0])
normal/=abs(normal)
pt=complex(*line.interpolate(.5,normalized=True).coords[0])
if poly.contains(line.interpolate(.5,normalized=True)):
    raise RuntimeError()
if ((complex(poly.centroid.x,poly.centroid.y)-complex(*a))/normal).real>0:
    normal=-normal
with TemporaryDirectory() as tmp:
    w=Workbench()
    w.path=Path(tmp)/"qa.nssproj"
    w.resize(1366,768)
    w.import_path(root.parent/"G4-29-MATRIX/B43.dxf")
    w.cards["C"].click()
    w.accept_layout([d])
    w.show()
    app.processEvents()
    w.edit_board.click()
    view=w.canvas
    view.resetTransform()
    view.scale(4,4)
    view.centerOn(pt.real,-pt.imag)
    def point(p):
        return view.mapFromScene(p.real,-p.imag)
    QTest.mousePress(view.viewport(),Qt.LeftButton,Qt.NoModifier,point(pt-normal))
    QTest.mouseRelease(view.viewport(),Qt.LeftButton,Qt.NoModifier,point(pt+4*normal))
    started=time.monotonic()
    while w.busy() and time.monotonic()-started<65:
        app.processEvents()
        time.sleep(.02)
    print(w.status.text(),flush=True)
    assert not w.busy() and w.layouts[0]["manual_edits"][-1]["mode"]=="bend"
    print(w.layouts[0]["manual_edits"][-1],flush=True)
    report=planar.export_plan(w.raw,w.layouts,root/"drag.dxf")
    (root/"drag-readback.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    assert report["regions"][0]["closure_error_mm2"]==0
    w.close()
