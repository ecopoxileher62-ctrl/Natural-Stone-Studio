import faulthandler;faulthandler.dump_traceback_later(45,exit=True)
import json, time
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import QApplication,QMenu
from PySide6.QtTest import QTest
from nss_app.ui.workbench import Workbench
from nss_app.services import planar
root=Path(__file__).resolve().parent
app=QApplication.instance() or QApplication([])
d=json.loads((root.parent/'G4-66-FIELD/field/C-1-1800-standard/1/layout.json').read_bytes())
with TemporaryDirectory() as tmp:
    w=Workbench()
    w.path=Path(tmp)/"qa.nssproj"
    w.resize(1366,768)
    w.import_path(root.parent/'G4-29-MATRIX/B43.dxf')
    w.cards["C"].click()
    w.sizes[0].setValue(1800)
    w.sizes[1].setValue(1200)
    w.accept_layout([d])
    w.show()
    app.processEvents()
    w.canvas.fit()
    w.edit_board.click()
    x,y=d["faces"][0]["center"]
    pos=w.canvas.mapFromScene(x,-y)
    def choose():
        menu=app.activePopupWidget()
        action=next(a for a in menu.actions() if "此板" in a.text())
        QTest.mouseClick(menu,Qt.LeftButton,Qt.NoModifier,menu.actionGeometry(action).center())
    for btn in [Qt.LeftButton,Qt.RightButton]:
        QTimer.singleShot(150,choose)
        QTest.mouseClick(w.canvas.viewport(),btn,Qt.NoModifier,pos)
        app.processEvents()
        if btn==Qt.LeftButton:
            assert w.layouts[0]["locked_stones"]==[d["faces"][0]["number"]]
            w.grab().save(str(root/"lock.png"))
        else:
            assert w.layouts[0]["locked_stones"]==[]
    print("click and right click OK",w.width(),w.height())
    for mode in ("equal","variable","tight"):
        w.joint.setCurrentIndex(w.joint.findData(mode))
        w.joint_only.click()
        app.processEvents()
        print(mode,w.status.text())
        a=w.layouts[0]
        assert a["request"]["joint_mode"]==mode
        assert a["seams"]==d["seams"]
        report=planar.export_plan(w.raw,[a],root/f"{mode}.dxf")
        (root/f"{mode}-readback.json").write_text(json.dumps(report,indent=2),encoding="utf8")
        assert report["regions"][0]["closure_error_mm2"]==0
        print("readback",report["faces"],report["seams"],min(a.get("joint_widths_mm",[0])),max(a.get("joint_widths_mm",[0])))
    ref=next(iter(planar.references().values()))
    print("reference asset type",type(ref[0]))
    blob=Path(ref[0]).read_bytes() if isinstance(ref[0],Path) else ref[0]
    digest=sha256(blob).hexdigest()
    w.attach("reference","A",blob,lambda ws,key:None)
    w.update_image(digest,name="图库测试")
    assert w.library.itemText(w.library.findData(digest))=="图库测试"
    w.update_image(digest,hide=True)
    assert w.library.findData(digest)<0
    w.update_image(digest,hide=False)
    assert w.library.findData(digest)>0
    print("library rename, hide and restore OK")
    w.close()
