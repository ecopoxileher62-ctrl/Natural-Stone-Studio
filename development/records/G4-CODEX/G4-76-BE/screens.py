import sys,json
from pathlib import Path
from tempfile import TemporaryDirectory
from PySide6.QtWidgets import QApplication,QDialog
from PySide6.QtCore import QTimer
from PySide6.QtGui import QFontDatabase
from nss_app.ui.workbench import Workbench
app=QApplication([])
QFontDatabase.addApplicationFont("C:/Windows/Fonts/msyh.ttc")
root=Path(__file__).resolve().parent
with TemporaryDirectory() as tmp:
    w=Workbench()
    w.path=Path(tmp)/"test.nssproj"
    w.resize(1366,768)
    w.show()
    w.import_path(root/"runB45/source.dxf")
    assert len(w.boundaries)==1
    for name in sys.argv[1:]:
        path=root/name
        d=json.loads((path/"layout.json").read_bytes())
        w.accept_layout([d])
        app.processEvents()
        w.fit_views()
        for color in [False,True]:
            w.layers[2].setChecked(False)
            w.layers[3].setChecked(color)
            app.processEvents()
            w.fit_views()
            w.canvas.grab().save(str(path/("grade.png" if color else "line.png")))
        print(name,len(w.layouts[0]["faces"]))
    w.edit_board.setChecked(True)
    w.show_picks({(1,f["number"]) for f in w.layouts[0]["faces"][:3]})
    before=w.history.currentData()
    def reject():
        dlg=app.activeModalWidget()
        assert isinstance(dlg,QDialog)
        dlg.reject()
    QTimer.singleShot(150,reject)
    w.cancelled=False
    w.preview_picks(w.layouts)
    assert w.history.currentData()==before and "取消" in w.status.text()
    print("cancel preview preserved version")
    w.close()
