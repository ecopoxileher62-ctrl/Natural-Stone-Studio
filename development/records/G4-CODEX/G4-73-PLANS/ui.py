from pathlib import Path
import json,time
from PySide6.QtWidgets import QApplication
from nss_app.ui.workbench import Workbench
from nss_app.services import planar
from tempfile import TemporaryDirectory

root=Path(__file__).resolve().parent
app=QApplication.instance() or QApplication([])
from PySide6.QtGui import QFontDatabase
if Path("C:/Windows/Fonts/msyh.ttc").exists():
    QFontDatabase.addApplicationFont("C:/Windows/Fonts/msyh.ttc")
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
    import ezdxf
    from paving_controls import apply_joints
    doc=ezdxf.readfile(cad)
    model=doc.modelspace()
    for item in list(model):
        model.add_entity(item.copy().translate(16000,0,0))
    cad=root/"two.dxf"
    doc.saveas(cad)
    other=json.loads(json.dumps(layout))
    other["request"]["region"]=2
    other["locked_stones"]=[]
    other["origin"][0]+=16000
    for f in other["faces"]:
        f["number"]=f["number"].replace("R1-","R2-")
        for pt in f["ring"]:
            pt[0]+=16000
    for line in other["seams"]+[other["blank_domain"]["shell"]]+other["blank_domain"]["holes"]:
        for pt in line:
            pt[0]+=16000
    other.update(apply_joints(other["faces"],other["seams"],other["request"],other["joint_slots"]))
    other=json.loads(json.dumps(other))
    w.import_path(cad)
    w.cards["A"].click()
    w.sizes[0].setValue(1200)
    w.sizes[1].setValue(1200)
    w.accept_layout([layout,other])
    w.show()
    app.processEvents()
    from nss_app.ui.workbench import PlanCenter
    from PySide6.QtCore import Qt,QPoint
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QMenu
    w.save_plan("原方案")
    first=w.history.currentData()
    fresh=json.loads((root.parent/"G4-71-REPACK/ui-44.json").read_bytes())
    w.board_ready(fresh)
    w.sizes[0].setValue(1600)
    w.save_plan("备选")
    second=w.history.currentData()
    assert first!=second
    w.activate_plan("原方案",second)
    assert w.layouts==[layout,other] and w.sizes[0].value()==1200
    w.activate_plan("备选",first)
    assert w.layouts==[fresh,other] and w.sizes[0].value()==1600
    dlg=PlanCenter(w)
    dlg.show()
    app.processEvents()
    assert dlg.changed==[1]
    dlg.grab().save(str(root/"plans.png"))
    dlg.swap()
    dlg.select_changed()
    dlg.combine()
    print("combine",dlg.note.text(),w.history.currentText())
    assert w.layouts==[fresh,other] and w.history.currentData() not in (first,second)
    assert w.compare.currentData()==first
    w.restore(w.commands.undo)
    assert w.history.currentData()==second
    w.restore(w.commands.redo)
    app.processEvents()
    w.canvas.scale(1.6,1.6)
    w.canvas.navigated.emit(w.canvas)
    assert w.canvas.transform()==w.other.transform()
    print("compare, switch, combine, undo redo, linked zoom OK")
    w.resize(1366,768)
    app.processEvents()
    print("size",w.size().width(),w.size().height())
    w.grab().save(str(root/"pair.png"))
    import faulthandler
    faulthandler.dump_traceback_later(12, exit=True)
    w.fit_views()
    w.edit_board.setChecked(True)
    full=w.canvas.viewport().rect()
    from PySide6.QtCore import QTimer
    def choose():
        menu=app.activePopupWidget()
        print(type(menu))
        if menu:
            QTest.keyClick(menu,Qt.Key_Down)
            QTest.keyClick(menu,Qt.Key_Return)
    def drag():
        QTest.mousePress(w.canvas.viewport(),Qt.LeftButton,Qt.ControlModifier,QPoint(2,2))
        QTest.mouseMove(w.canvas.viewport(),full.bottomRight()-QPoint(2,2))
        QTest.mouseRelease(w.canvas.viewport(),Qt.LeftButton,Qt.ControlModifier,full.bottomRight()-QPoint(2,2))
    w.edit_board.setChecked(False)
    selected=[]
    def inspect_selection():
        dialog=app.activeModalWidget()
        selected.extend(i for i in dialog.ids if dialog.table.item(i-1,0).checkState()==Qt.Checked)
        dialog.reject()
    QTimer.singleShot(100,inspect_selection)
    drag()
    print("region selection",selected)
    assert selected==[1,2]
    w.edit_board.setChecked(True)
    QTimer.singleShot(100,choose)
    drag()
    print([len(d.get("locked_stones",[])) for d in w.layouts])
    assert sum(len(d.get("locked_stones",[])) for d in w.layouts)>1
    locked=w.layouts
    before=w.history.currentData()
    try:
        w.combine_versions(before,first,[1])
    except ValueError as exc:
        assert "锁定" in str(exc)
    else:
        raise AssertionError("locked conflict accepted")
    assert w.history.currentData()==before and w.layouts==locked
    print("lock conflict blocked")
    w.restore(w.commands.undo)
    assert w.layouts==[fresh,other]
    w.restore(w.commands.redo)
    assert w.layouts==locked
    w.batch_lock({d["request"]["region"]:d["locked_stones"] for d in locked},False)
    assert all(not d["locked_stones"] for d in w.layouts)
    assert w.persist()
    again=Workbench()
    again.open_path(w.path)
    assert again.layouts==w.layouts
    again.activate_plan("原方案")
    assert again.layouts==[layout,other]
    again.activate_plan("备选")
    assert again.layouts==[fresh,other]
    print("bulk lock unlock history + plan reopen OK")
    report=planar.export_plan(again.raw,again.layouts,root/"two-out.dxf")
    (root/"two-report.json").write_text(json.dumps(report))
    print("region 2 unchanged, undo redo reopen OK",report["regions"])
    assert len(report["regions"])==2 and all(d["holes"]==2 and d["closure_error_mm2"]==0 for d in report["regions"])
    faulthandler.cancel_dump_traceback_later()
    again.close()
    w.close()

