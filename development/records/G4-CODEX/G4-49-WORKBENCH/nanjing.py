from pathlib import Path
from unittest.mock import patch
import json
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
from nss_app.ui.workbench import Workbench, RegionManager
from nss_app.ui.main_window import install_chinese_font

root = Path(__file__).resolve().parent
nj = root.parent/"G4-48-NJ"
app = QApplication([])
app.setStyle("Fusion")
install_chinese_font(app)
w = Workbench()
w.resize(1366, 720)
w.show()
w.path = root/"nanjing.nssproj"
w.import_path(nj/"南京大区碎拼.dxf")
layouts = [json.loads((nj/"full"/str(i)/"layout.json").read_bytes()) for i in range(1,26)]
w.accept_layout(layouts)
w.reuse_version()
print(w.status.text(), w.settings()["all"])
assert w.persist()
w.new()
with patch.object(QFileDialog,"getOpenFileName",return_value=(str(root/"nanjing.nssproj"), "")):
    w.open_file()
assert w.layouts == layouts
app.processEvents()
w.fit_views()
w.grab().save(str(root/"nj.png"))
dlg = RegionManager(w)
assert not dlg.missing and len(dlg.selected())==25
dlg.select((3, 6, 25))
dlg.show()
app.processEvents()
dlg.grab().save(str(root/"nj-regions.png"))
dlg.locate(24,0)
assert w.region.currentIndex()==25
print(w.result.text(), w.size())
with patch.object(QMessageBox,"question",return_value=QMessageBox.Yes), patch.object(QFileDialog,"getSaveFileName",return_value=(str(root/"nj.dxf"),"")):
    w.export_file()
print(w.status.text())
assert "回读通过" in w.status.text()
w.close()
