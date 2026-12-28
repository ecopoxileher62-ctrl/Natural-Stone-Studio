"""Draw the measured gross rings at one common scale, without resampling them."""
from PySide6.QtGui import QImage,QPainter,QColor,QPen,QPolygonF,QFont
from PySide6.QtCore import Qt,QPointF,QRectF
from PySide6.QtWidgets import QApplication
from nss_app.ui.main_window import install_chinese_font
from pathlib import Path
import json
app=QApplication([])
install_chinese_font(app)
root=Path(__file__).resolve().parent
image=QImage(1660,1530,QImage.Format_RGB32)
image.fill(QColor("#edf1f2"))
p=QPainter(image)
p.setRenderHint(QPainter.Antialiasing)
p.setFont(QFont(app.font().family(),12))
for col,(name,title) in enumerate([("small","偏小 · 小板多"),("standard","标准"),("large","偏大 · 大板多 · 穿插"),("mixed","标准 · 穿插"),("custom","自定义原图 · 更贴近")]):
    p.setPen(QColor("#123d48"))
    p.drawText(QRectF(col*332,2,332,50),Qt.AlignCenter,title)
    for row,style in enumerate("ABCDE"):
        path=root/style/name
        p.save()
        p.translate(col*332,50+row*296)
        p.fillRect(4,4,324,288,Qt.white)
        p.drawText(16,28,style)
        if not (path/"verified.json").exists():
            p.drawText(90,146,"未通过生成或复核")
            p.restore()
            continue
        stats=json.loads((path/"verified.json").read_bytes())
        layout=json.loads((path/"8/layout.json").read_bytes())
        rings=[f["ring"] for f in layout["faces"]]
        x,y=zip(*(pt for ring in rings for pt in ring))
        if not row and not col:
            s=min(298/(max(x)-min(x)),208/(max(y)-min(y)))
            cx,cy=(max(x)+min(x))/2,(max(y)+min(y))/2
        for ring in rings:
            p.setBrush(QColor("#eeeae2"))
            p.setPen(QPen(QColor("#34464c"),1.5))
            p.drawPolygon(QPolygonF([QPointF(166+s*(a-cx),130-s*(b-cy)) for a,b in ring]))
        p.setPen(QColor("#007163" if stats["passed"] else "#b34326"))
        p.drawText(QRectF(0,240,332,45),Qt.AlignCenter,str(stats["count"])+" 块  "+" / ".join(f"{stats['shares'][k]:.1%}" for k in "PMS"))
        p.restore()
p.end()
assert image.save(str(root/"matrix.png"))
