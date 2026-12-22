"""Smoke test for real cancellation, including allocated score subprocesses."""
import os
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtWidgets import QApplication
from nss_app.ui.workbench import Workbench

app = QApplication([])
w = Workbench()
with TemporaryDirectory() as tmp:
    w.path = Path(tmp)/"cancel.nssproj"
    w.import_path(Path(sys.argv[1]).resolve())
    for spin,size in zip(w.sizes,(1200,600)):
        spin.setValue(size)
    w.cards["A"].click()
    w.generate.click()
    t = time.monotonic()
    while "分缝1/2" not in w.status.text():
        app.processEvents()
        if not w.busy() or time.monotonic()-t > 60:
            w.generate.click()
            raise RuntimeError(w.status.text())
        time.sleep(.02)
    w.layers[0].click()
    assert w.canvas.isEnabled() and w.history.isEnabled() and w.generate.isEnabled()
    assert not any(widget.isEnabled() for widget in w.mutations)
    print(w.status.text(), w.generate.text())
    w.generate.click()
    t = time.monotonic()
    while w.busy():
        app.processEvents()
        time.sleep(.02)
    assert not w.layouts and w.project.workspace.get("next_seed",43)==43
    assert all(widget.isEnabled() for widget in w.mutations)
    print(w.status.text(), round(time.monotonic()-t,3), "seconds")
    w.close()
