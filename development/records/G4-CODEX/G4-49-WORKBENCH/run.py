"""Run from repository root with application on PYTHONPATH and Qt offscreen."""
import time
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from nss_app.ui.workbench import Workbench, RegionManager, Path, QFileDialog, QInputDialog, QMessageBox, deepcopy
from nss_app.ui.main_window import install_chinese_font

root = Path(__file__).resolve().parent
app = QApplication([])
app.setStyle("Fusion")
install_chinese_font(app)
w = Workbench()
w.resize(1366, 720)
w.show()
path = root / "design.nssproj"
w.path = path
w.root = root
w.import_path(Path("application/fixtures/two_small_regions.dxf"))
print(w.status.text(), w.settings())

def wait(n):
    start = time.monotonic()
    while w.busy():
        app.processEvents()
        time.sleep(.03)
        assert time.monotonic()-start < 300
    print(w.status.text(), w.result.text(), w.history.count(), w.size())
    assert w.history.count() == n+1

dlg = RegionManager(w)
dlg.select((1,))
dlg.run.click()
wait(1)
assert not w.export.isEnabled()
first = deepcopy(w.layouts[0])
dlg = RegionManager(w)
assert dlg.missing == (2,)
dlg.fill.click()
wait(2)
assert w.layouts[0] == first and w.export.isEnabled()
print("Retained region unchanged", len(w.layouts))
with patch.object(QInputDialog, "getText", return_value=("补齐全图", True)):
    w.rename_version()
dlg = RegionManager(w)
dlg.select((1, 2))
dlg.run.click()
wait(3)
w.history.setCurrentIndex(2)
w.compare.setCurrentIndex(3)
w.persist()
w.new()
with patch.object(QFileDialog,"getOpenFileName",return_value=(str(path),"")):
    w.open_file()
print(w.history.currentText(), w.compare.currentIndex(), w.status.text())
assert w.history.currentText()=="补齐全图" and w.compare.currentIndex()==3
assert w.layouts[0] == first
app.processEvents()
w.fit_views()
w.grab().save(str(root/"workspace.png"))
dlg = RegionManager(w)
dlg.show()
app.processEvents()
dlg.grab().save(str(root/"regions.png"))
dlg.reject()
with patch.object(QMessageBox,"question",return_value=QMessageBox.Yes), patch.object(QFileDialog,"getSaveFileName",return_value=(str(root/"plan.dxf"),"")):
    w.export_file()
print(w.status.text())
assert "回读通过" in w.status.text()
w.close()
