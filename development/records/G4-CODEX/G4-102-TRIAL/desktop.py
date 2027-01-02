import sys,os,ctypes,traceback
from pathlib import Path
root=Path(__file__).resolve().parent
sys.stdout=sys.stderr=open(root/(Path(__file__).stem+".log"),"w",encoding="utf8",buffering=1)
assert not ctypes.windll.shell32.IsUserAnAdmin() and sys.flags.isolated
print("isolated without admin",sys.executable)
from pathlib import Path
import json,time
from PySide6.QtWidgets import QApplication
from nss_app.ui.workbench import Workbench
from nss_app.services import planar
from tempfile import TemporaryDirectory

root=Path(__file__).resolve().parent
app=QApplication.instance() or QApplication([])
from unittest.mock import patch
import sys,ctypes
from PySide6.QtWidgets import QFileDialog
from PySide6.QtGui import QFontDatabase
print("isolated",sys.flags.isolated,"platform",app.platformName(),"admin",ctypes.windll.shell32.IsUserAnAdmin())
assert sys.flags.isolated and app.platformName()=="windows"
if Path("C:/Windows/Fonts/msyh.ttc").exists():
    QFontDatabase.addApplicationFont("C:/Windows/Fonts/msyh.ttc")
import ezdxf,faulthandler
from copy import deepcopy
from nss_app.ui.workbench import RegionManager
from PySide6.QtCore import Qt,QTimer,QPointF
from PySide6.QtTest import QTest
faulthandler.dump_traceback_later(240,exit=True)
def wait(w):
    while w.busy():
        app.processEvents()
        time.sleep(.02)
    print(w.status.text())
    assert w.layouts and not w.project.workspace.get("pending_batch")
def choose():
    menu=app.activePopupWidget()
    QTest.keyClick(menu,Qt.Key_Down)
    QTest.keyClick(menu,Qt.Key_Return)
with TemporaryDirectory() as temp:
    w=Workbench(); w.root=root/("收件工作区" if Path(__file__).stem=="receive" else "发件工作区")
    w.path=Path(temp)/"batch.nssproj"
    w.setAttribute(Qt.WA_DontShowOnScreen)
    w.resize(1366,768)
    assert "v0.3.11-trial" in w.windowTitle()
    assert Path(planar.__file__).resolve().is_relative_to(Path(sys.executable).resolve().parents[1])
    w.show()
    doc=ezdxf.new()
    doc.units=4
    for x in (0,5000,10000):
        doc.modelspace().add_lwpolyline([(x,0),(x+4000,0),(x+4000,3000),(x,3000)],close=True)
    cad=root/"three.dxf"
    doc.saveas(cad)
    w.import_path(cad)
    assert len(w.boundaries)==3
    w.cards["C"].click()
    w.sizes[0].setValue(1800)
    w.sizes[1].setValue(1200)
    w.region.setCurrentIndex(2)
    w.cards["A"].click()
    w.region.setCurrentIndex(0)
    print(w.settings())
    w.start()
    wait(w)
    original=deepcopy(w.layouts)
    (root/"original.json").write_text(json.dumps(original))
    w.region.setCurrentIndex(2)
    w.joint.setCurrentIndex(w.joint.findData("equal"))
    w.widths[0].setValue(4)
    w.region.setCurrentIndex(0)
    dlg=RegionManager(w)
    dlg.source.setCurrentIndex(2)
    dlg.select([1,2])
    dlg.fields[planar.JOINT_KEYS].setChecked(True)
    dlg.setAttribute(Qt.WA_DontShowOnScreen)
    dlg.show()
    app.processEvents()
    dlg.grab().save(str(root/"batch.png"))
    dlg.partial_apply(True)
    wait(w)
    assert w.settings()["all"]["joint_mm"]==0 and "3" not in w.settings()
    print([(d["request"]["style"],d["request"]["joint_mm"]) for d in w.layouts])
    assert w.layouts[2]==original[2]
    for a,b in zip(w.layouts[:2],original[:2]):
        assert a["request"]["joint_mm"]==4 and a["request"]["style"]==b["request"]["style"]
        assert a["seams"]==b["seams"]
    print("joint-only update preserved layouts and styles")
    dlg=RegionManager(w)
    dlg.submit([1,2])
    wait(w)
    assert w.layouts[2]==original[2] and all(a["seams"]!=b["seams"] for a,b in zip(w.layouts[:2],original[:2]))
    print("regenerated two regions, third unchanged")
    w.edit_board.setChecked(True)
    app.processEvents()
    w.fit_views()
    for d in w.layouts[:2]:
        x,y=d["faces"][0]["center"]
        QTest.mouseClick(w.canvas.viewport(),Qt.LeftButton,Qt.ShiftModifier,w.canvas.mapFromScene(QPointF(x,-y)))
    assert len(w.picks)==2
    print(w.picks,w.size())
    w.grab().save(str(root/"multi.png"))
    w.batch_lock({i:[n for j,n in w.picks if j==i] for i,n in w.picks},True)
    assert all(len(d["locked_stones"])==1 for d in w.layouts[:2])
    assert w.layouts[2]==original[2]
    locked=deepcopy(w.layouts)
    dlg=RegionManager(w)
    dlg.select([1,2,3])
    dlg.fields[planar.JOINT_KEYS].setChecked(True)
    before=deepcopy(w.settings())
    dlg.partial_apply(True)
    assert "锁定" in dlg.summary.text() and before==w.settings() and not w.busy()
    print("blocked locked update without partial settings")
    dlg.reject()
    w.restore(w.commands.undo)
    assert w.layouts!=locked
    w.restore(w.commands.redo)
    assert w.layouts==locked
    assert w.persist()
    w.save_plan("跨机方案")
    assert w.persist()
    with patch.object(QFileDialog,"getSaveFileName",return_value=(str(root/"transfer.nssproj"),"")):
        w.transfer_copy()
    print(w.status.text())
    assert "1 套整图方案" in w.status.text() and "0 套参数预设" in w.status.text()
    assert (root/"transfer.nssproj").exists()
    (root/"final.json").write_text(json.dumps(locked))
    w.close()

print("PASS")

