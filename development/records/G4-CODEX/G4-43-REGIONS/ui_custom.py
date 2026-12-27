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
from nss_app.services import planar
from time import sleep
with patch.object(QFileDialog,'getOpenFileName',return_value=(str(here/'local.nssproj'),'')):
    w.open_file()
w.path=here/'custom.nssproj'
app.processEvents()
orig=digest(w.layouts[0])
w.region.setCurrentIndex(2)
path,key=planar.references()['A']
with patch.object(QFileDialog,'getOpenFileName',return_value=(str(path),'')):
    w.custom()
assert w.region.currentIndex()==2 and w.library.currentData()==key
w.fidelity.setCurrentIndex(w.fidelity.findData('close'))
assert w.settings()['2']['custom_sha']==key and 'custom_sha' not in w.settings()['all']
w.generate.click()
deadline=monotonic()+160
while w.busy() and monotonic()<deadline:
    app.processEvents()
    sleep(.05)
print(w.status.text(),w.result.text(),flush=True)
assert w.layouts[1]['request']['custom_sha']==key
assert w.layouts[1]['request']['fidelity']=='close'
assert digest(w.layouts[0])==orig
print(orig,w.layouts[1]['request'])
assert w.persist()
with patch.object(QFileDialog,'getOpenFileName',return_value=(str(w.path),'')):
    w.open_file()
w.region.setCurrentIndex(2)
assert w.library.currentData()==key and w.fidelity.currentData()=='close'
w.compare.setCurrentIndex(3)
for _ in range(6):app.processEvents()
w.grab().save(str(here/'custom.png'))
print(planar.export_plan(w.raw,w.layouts,here/'custom.dxf'))
w.cards['A'].click()
assert 'custom_sha' not in w.settings()['2']
w.restore(w.commands.undo)
w.close()
