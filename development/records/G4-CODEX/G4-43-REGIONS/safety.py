import os
os.environ["QT_QPA_PLATFORM"]="offscreen"
from pathlib import Path
from unittest.mock import patch
import json
from PySide6.QtWidgets import QApplication,QFileDialog,QMessageBox
from PySide6.QtGui import QFontDatabase
from nss_app.ui.workbench import Workbench
here=Path(__file__).resolve().parent
data=here.parent/"G4-28-CONTROLS"
app=QApplication([])
for font in ("msyh.ttc","arial.ttf"):
    QFontDatabase.addApplicationFont("C:/Windows/Fonts/"+font)
w=Workbench()
w.resize(1366,700)
w.show()
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt
from hashlib import sha256
from time import monotonic
def digest(layout):
    return sha256(json.dumps(layout,sort_keys=True).encode()).hexdigest()
from time import sleep
from PySide6.QtCore import QPoint
from shapely.geometry import Polygon
def settle():
    for _ in range(4):app.processEvents()
def click(pt):
    QTest.mouseClick(w.canvas.viewport(),Qt.LeftButton,pos=w.canvas.mapFromScene(pt.x,-pt.y))
w.path=here/'hole.nssproj'
w.import_path(here.parents[3]/'application/fixtures/single_region_with_hole.dxf')
settle()
paths=sorted(w.boundaries[0]['paths'],key=lambda a:Polygon(a).area,reverse=True)
assert len(paths)>1
click(Polygon(paths[1]).representative_point())
assert w.region.currentIndex()==0
pt=w.canvas.mapFromScene(w.canvas.regions[0].boundingRect().center())
QTest.mousePress(w.canvas.viewport(),Qt.LeftButton,pos=pt)
QTest.mouseMove(w.canvas.viewport(),pt+QPoint(80,0))
QTest.mouseRelease(w.canvas.viewport(),Qt.LeftButton,pos=pt+QPoint(80,0))
assert w.region.currentIndex()==0
click(Polygon(paths[0],paths[1:]).representative_point())
assert w.region.currentIndex()==1
print("hole ignored, drag ignored, stone domain selected")
assert w.persist()
with patch.object(QFileDialog,'getOpenFileName',return_value=(str(here/'local.nssproj'),'')):
    w.open_file()
w.path=here/'failure.nssproj'
w.region.setCurrentIndex(1)
w.history.setCurrentIndex(0)
w.generate.click()
assert not w.busy()
w.history.setCurrentIndex(w.history.count()-1)
before=digest(w.layouts),w.history.count(),w.project.workspace["next_seed"]
with patch('nss_app.services.planar.generate',side_effect=ValueError("injected rejection")):
    w.generate.click()
    while w.busy():
        app.processEvents()
        sleep(.03)
assert 'injected' in w.status.text()
assert before==(digest(w.layouts),w.history.count(),w.project.workspace["next_seed"])
print("Missing base rejected, injected failure preserves full layout, history and seed",before)
w.close()
