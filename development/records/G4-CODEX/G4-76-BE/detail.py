import json
from pathlib import Path
import numpy as np
from PySide6.QtCore import Qt,QRectF
from PySide6.QtWidgets import QApplication,QWidget,QHBoxLayout,QVBoxLayout,QLabel
from PySide6.QtGui import QFontDatabase
from nss_app.ui.workbench import Canvas
root=Path(__file__).resolve().parent
app=QApplication([])
QFontDatabase.addApplicationFont("C:/Windows/Fonts/msyh.ttc")
panel=QWidget()
panel.resize(1120,550)
panel.setStyleSheet("QLabel {font:14pt Microsoft YaHei;color:#134339;}")
row=QHBoxLayout(panel)
views=[]
for name,label in [("oldB45","修复前 · B  45"),("runB45","修复后 · B  45")]:
    data=json.loads((root/name/"layout.json").read_bytes())
    pts=np.vstack([q["ring"] for q in data["faces"]])
    a=pts.min(axis=0)
    target=a+(pts.max(axis=0)-a)*[(416-216)/(1024-216),(778-451)/(778-42)]
    col=QVBoxLayout()
    row.addLayout(col)
    col.addWidget(QLabel(label))
    view=Canvas()
    col.addWidget(view)
    views.append(view)
    view.draw([], [data],[False,True,False,False])
panel.show()
app.processEvents()
for v in views:
    v.fitInView(QRectF(target[0]-840,-target[1]-750,1680,1500),Qt.KeepAspectRatio)
panel.grab().save(str(root/"comparison.png"))
