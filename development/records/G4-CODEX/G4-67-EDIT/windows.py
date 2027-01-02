import json
from pathlib import Path
from tempfile import TemporaryDirectory
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from nss_app.ui.workbench import Workbench
root=Path(__file__).resolve().parent
app=QApplication([])
with TemporaryDirectory() as tmp:
    w=Workbench()
    w.setAttribute(Qt.WA_DontShowOnScreen)
    w.path=Path(tmp)/'qa.nssproj'
    w.resize(1366,768)
    w.import_path(root.parent/'G4-29-MATRIX/B43.dxf')
    w.cards['C'].click()
    w.sizes[0].setValue(1800)
    w.sizes[1].setValue(1200)
    w.accept_layout([json.loads((root/'size.json').read_bytes())])
    w.show()
    app.processEvents()
    w.edit_board.click()
    w.apply_board(0,'R1-M04','lock',0,None)
    w.layers[2].setChecked(False)
    app.processEvents()
    w.canvas.fit()
    print(w.width(),w.height())
    w.grab().save(str(root/'windows.png'))
    w.close()
