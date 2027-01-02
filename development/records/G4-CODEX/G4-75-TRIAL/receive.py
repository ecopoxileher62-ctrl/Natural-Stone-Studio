import json,sys,ctypes
from pathlib import Path
from copy import deepcopy
from unittest.mock import patch
from PySide6.QtWidgets import QApplication,QMessageBox,QFileDialog
from PySide6.QtCore import Qt
from nss_app.ui.workbench import Workbench
from nss_app.services import planar,transfer
root=Path(__file__).parent
app=QApplication([])
assert sys.flags.isolated and app.platformName()=="windows"
print("admin",ctypes.windll.shell32.IsUserAnAdmin())
w=Workbench()
w.setAttribute(Qt.WA_DontShowOnScreen)
w.show()
assert w.open_path(root/"迁移 & 副本.nssproj"),w.status.text()
w.activate_plan("跨机方案")
assert w.layouts==json.loads((root/"final.json").read_bytes())
print("identical",len(w.layouts),"regions",len(w.project.workspace["versions"]),"versions")
bad=deepcopy(w.project)
bad.workspace["drawing_plans"]["跨机方案"]["version"]="missing"
try:
    transfer.check_links(bad,w.assets,3,w.styles)
except ValueError as e:
    print(e)
    assert "引用失效" in str(e)
else:
    raise AssertionError()
with patch.object(QMessageBox,"question",return_value=QMessageBox.No):
    w.export_file()
    assert "取消导出" in w.status.text()
with patch.object(QMessageBox,"question",return_value=QMessageBox.Yes),patch.object(QFileDialog,"getSaveFileName",return_value=(str(root/"out.dxf"),"")),patch.object(planar,"export_plan",wraps=planar.export_plan):
    w.export_file()
    print(w.status.text())
    assert "回读通过" in w.status.text()
w.close()
