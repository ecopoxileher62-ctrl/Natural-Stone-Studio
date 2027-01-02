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
def generate(i):
    app.processEvents()
    pt=w.canvas.mapFromScene(w.canvas.regions[i-1].boundingRect().center())
    QTest.mouseClick(w.canvas.viewport(),Qt.LeftButton,pos=pt)
    assert w.region.currentIndex()==i
    if i==2:
        w.stone_scale.setCurrentIndex(w.stone_scale.findData('small'))
    else:
        assert w.stone_scale.currentData()=='standard'
    n=w.history.count()
    w.generate.click()
    deadline=monotonic()+150
    while w.busy() and monotonic()<deadline:
        app.processEvents(); __import__("time").sleep(.05)
    print(w.status.text(),w.result.text(),flush=True)
    assert w.history.count()==n+1 and not w.busy()
    assert w.region.currentIndex()==i
    assert w.stone_scale.currentData()==('small' if i==2 else 'standard')
    print([(x['request']['region'],x['request']['seed'],digest(x)) for x in w.layouts],flush=True)
w.path=here/'local.nssproj'
w.import_path(here.parents[3]/'application/fixtures/two_small_regions.dxf')
for field in w.sizes: field.setValue(1200)
generate(2)
assert not w.export.isEnabled()
old=digest(w.layouts[0])
generate(1)
assert digest(w.layouts[1])==old and w.export.isEnabled()
left=digest(w.layouts[0])
generate(2)
assert digest(w.layouts[0])==left and digest(w.layouts[1])!=old
assert w.project.workspace["next_seed"]==46
from nss_app.services import planar
print(planar.export_plan(w.raw,w.layouts,here/'local.dxf'))
w.grab().save(str(here/'local.png'))
assert w.persist()
w.close()

