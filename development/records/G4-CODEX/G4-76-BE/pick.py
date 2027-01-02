from pathlib import Path
import json,time
from PySide6.QtWidgets import QApplication
from nss_app.ui.workbench import Workbench
from nss_app.services import planar
from tempfile import TemporaryDirectory

root=Path(__file__).resolve().parent
app=QApplication.instance() or QApplication([])
old=root.parent/"G4-70-BLANK"
cad=old/"bridge.dxf"
layout=json.loads((old/"bridge-43.json").read_bytes())
def wait(w):
    start=time.monotonic()
    while w.busy() and time.monotonic()-start<2400:
        app.processEvents()
        time.sleep(.02)
    assert not w.busy()
    print(w.status.text(),flush=True)

with TemporaryDirectory() as temp:
    w=Workbench()
    w.resize(1366,768)
    w.path=Path(temp)/"编辑.nssproj"
    w.import_path(cad)
    w.cards["A"].click()
    w.sizes[0].setValue(1200)
    w.sizes[1].setValue(1200)
    fixed=layout.pop("locked_stones")[0]
    w.accept_layout([layout])
    w.show()
    app.processEvents()
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QFontDatabase
    from PySide6.QtWidgets import QDialog
    QFontDatabase.addApplicationFont("C:/Windows/Fonts/msyh.ttc")
    w.edit_board.setChecked(True)
    w.show_picks({(1,f["number"]) for f in layout["faces"] if f["number"]!=fixed})
    def complete():
        dialog=app.activeModalWidget()
        if isinstance(dialog,QDialog):
            dialog.grab().save(str(root/"preview.png"))
            dialog.accept()
        else:
            QTimer.singleShot(100,complete)
    QTimer.singleShot(100,complete)
    w.repack_picks()
    wait(w)
    app.processEvents()
    assert w.layouts!=[layout]
    after=w.layouts[0]
    assert not after["locked_stones"]
    face=lambda data: next(f for f in data["faces"] if f["number"]==fixed)
    assert face(layout)==face(after)
    w.restore(w.commands.undo)
    assert w.layouts==[layout]
    w.restore(w.commands.redo)
    assert w.layouts==[after] and w.persist()
    again=Workbench()
    assert again.open_path(w.path) and again.layouts==[after]
    report=planar.export_plan(again.raw,again.layouts,root/"pick.dxf")
    (root/"pick-report.json").write_text(json.dumps(report))
    print("unchanged",fixed,len(layout["faces"]),len(after["faces"]),report["regions"][0]["closure_error_mm2"])
    again.close()
    w.close()
