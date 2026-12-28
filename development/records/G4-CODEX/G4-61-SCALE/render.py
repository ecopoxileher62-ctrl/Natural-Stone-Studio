from measure import root,measure
from pathlib import Path
import json
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QRectF,Qt,QPointF
from PySide6.QtGui import QImage,QPainter,QColor,QPen,QPolygonF,QFont
from nss_app.ui.main_window import install_chinese_font
app=QApplication([])
install_chinese_font(app)
image=QImage(1900,1630,QImage.Format_RGB32)
image.fill(QColor("#edf2f2"))
p=QPainter(image)
p.setRenderHint(QPainter.Antialiasing)
p.setFont(QFont(app.font().family(),14))
for r,(style,trial) in enumerate([("D","contrast"),("E","pairs")]):
    for col,folder in enumerate(("before",trial)):
        path=root/folder/f"{style}-1-1800-standard"/"1/layout.json"
        d=json.loads(path.read_bytes())
        stats=measure(path)
        rings=[f["ring"] for f in d["faces"]]
        xx,yy=zip(*(pt for ring in rings for pt in ring))
        x,y=col*950,r*815
        scale=min(912/(max(xx)-min(xx)),738/(max(yy)-min(yy)))
        cx,cy=(min(xx)+max(xx))/2,(min(yy)+max(yy))/2
        p.setPen(QColor("#11544d"))
        label="优化前" if col==0 else "优化后"
        p.drawText(QRectF(x,y+5,950,48),Qt.AlignCenter,f"{style}   {label}   ·   120 m²    |    邻板比 {stats['median']:.3f}    |    原图 {stats['ref']:.3f}")
        p.setPen(QPen(QColor("#263939"),1.15))
        p.setBrush(QColor("#fffdf8"))
        for ring in rings:
            p.drawPolygon(QPolygonF([QPointF(x+475+(u-cx)*scale,y+427-(v-cy)*scale) for u,v in ring]))
p.end()
assert image.save(str(root/"compare.png"))
