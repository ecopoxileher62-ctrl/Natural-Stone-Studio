import sys,os,ctypes,json
from pathlib import Path
root=Path(__file__).resolve().parent
repo=root.parents[3]
sys.stdout=sys.stderr=open(root/"standard.log","w",encoding="utf-8",buffering=1)
sys.path[:0]=[str(repo/"application"),str(repo/"src"),str(repo)]
os.chdir(repo)
from PySide6.QtWidgets import QApplication
from nss_app.ui.workbench import Workbench,RegionManager
from nss_app.ui.main_window import install_chinese_font
from nss_app.services import planar
app=QApplication([])
install_chinese_font(app)
app.setStyle("Fusion")
print(sys.executable,sys.flags.isolated,app.platformName(),ctypes.windll.shell32.IsUserAnAdmin())
assert sys.flags.isolated and app.platformName()=="windows" and not ctypes.windll.shell32.IsUserAnAdmin()
w=Workbench()
w.root=root/"普通用户"
w.root.mkdir(exist_ok=True)
w.resize(1366,720)
assert w.open_path(root/"second/batch.nssproj"),w.status.text()
assert len(w.layouts)==25
w.path=w.root/"续编 & 归档.nssproj"
w.show()
app.processEvents()
dlg=RegionManager(w)
dlg.groups.setCurrentText("主铺装")
dlg.pick_group.click()
assert len(dlg.selected())==20
dlg.show()
app.processEvents()
print("dialog",dlg.width(),dlg.height())
dlg.grab().save(str(root/"groups.png"))
dlg.reject()
assert w.persist()
assert w.open_path(w.path)
assert len(w.layouts)==25
w.close()
print("PASS")
