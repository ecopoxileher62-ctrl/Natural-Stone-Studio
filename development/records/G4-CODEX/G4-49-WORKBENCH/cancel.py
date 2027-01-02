from pathlib import Path
from unittest.mock import patch
from time import sleep, monotonic
from copy import deepcopy
from PySide6.QtWidgets import QApplication, QFileDialog
from nss_app.ui.workbench import Workbench, RegionManager

root = Path(__file__).resolve().parent
app = QApplication([])
w = Workbench()
with patch.object(QFileDialog, "getOpenFileName", return_value=(str(root/"design.nssproj"), "")):
    w.open_file()
w.path = root/"cancel.nssproj"
w.root = root
assert len(w.layouts)==2
before = deepcopy(w.layouts)
versions = w.history.count()
dialog = RegionManager(w)
dialog.run.click()
start = monotonic()
assert w.busy()
while w.busy() and monotonic()-start < 1:
    app.processEvents()
    sleep(.02)
assert w.busy()
w.generate.click()
while w.busy():
    app.processEvents()
    sleep(.03)
    assert monotonic()-start < 30
print(w.status.text(), w.history.count(), w.layouts==before, w.generate.isEnabled())
assert w.history.count()==versions and w.layouts==before and w.generate.isEnabled()
assert w.cancelled
w.close()
