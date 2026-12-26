import os
os.environ["QT_QPA_PLATFORM"]="offscreen"
from PySide6.QtWidgets import QApplication, QFileDialog
from nss_app.ui.workbench import Workbench
from pathlib import Path
from unittest.mock import patch
import json
from nss_app.services import project_store

root = Path(__file__).resolve().parent
app = QApplication([])
from PySide6.QtGui import QFontDatabase
for font in ("msyh.ttc", "arial.ttf"):
    QFontDatabase.addApplicationFont("C:/Windows/Fonts/"+font)
w = Workbench()
w.resize(1366, 700)
w.show()
app.processEvents()
w.path = root/"settings.nssproj"
w.import_path(root/"small/input.dxf")
for field in w.sizes:
    field.setValue(1200)
for field, value in ((w.joint,"variable"),(w.stone_scale,"small"),(w.area_mix,"more_small"),(w.placement,"mixed")):
    field.setCurrentIndex(field.findData(value))
w.widths[1].setValue(8)
app.processEvents()
settings = w.settings()
print("Window",w.width(),w.height(),settings)
assert w.persist()
with patch.object(QFileDialog,"getSaveFileName",return_value=(str(root/"preset.json"),"")):
    w.save_preset()
w.joint.setCurrentIndex(0)
with patch.object(QFileDialog,"getOpenFileName",return_value=(str(root/"preset.json"),"")):
    w.load_preset()
assert w.settings()==settings
with patch.object(QFileDialog,"getOpenFileName",return_value=(str(w.path),"")):
    w.open_file()
assert w.settings()==settings
layout = json.loads((root/"small/1/layout.json").read_bytes())
w.accept_layout([layout])
w.canvas.fit()
app.processEvents()
w.grab().save(str(root/"desktop.png"))
print(w.result.text(),w.result.toolTip())
w.close()
