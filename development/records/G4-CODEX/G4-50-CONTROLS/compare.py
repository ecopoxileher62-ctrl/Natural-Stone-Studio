"""Render real gross stone rings at a common scale, without modifying any reference."""
from PySide6.QtGui import QImage,QPainter,QColor,QPen,QPolygonF,QFont
from PySide6.QtCore import Qt,QPointF,QRectF
from PySide6.QtWidgets import QApplication
from nss_app.ui.main_window import install_chinese_font
from pathlib import Path
import json
app=QApplication([])
install_chinese_font(app)
root=Path(__file__).resolve().parent
image=QImage(1500,940,QImage.Format_RGB32)
image.fill(QColor("#f2f5f6"))
p=QPainter(image)
p.setRenderHint(QPainter.Antialiasing)
p.setFont(QFont(app.font().family(),13))
for n,(name,title) in enumerate([("standard","标准"),("ratio","大板多"),("mixed","大小穿插"),("close","自定义 A · 更贴近"),("balanced","自定义 A · 均衡"),("free","自定义 A · 更多变化")]):
    layout=json.loads((root/name/"4/layout.json").read_bytes())
    assert layout.get("effective_seed",43)==44
    rings=[f["ring"] for f in layout["faces"]]
    x,y=zip(*(pt for ring in rings for pt in ring))
    if not n:
        s=min(452/(max(x)-min(x)),348/(max(y)-min(y)))
        cx,cy=(max(x)+min(x))/2,(max(y)+min(y))/2
    p.save()
    p.translate(500*(n%3),470*(n//3))
    p.fillRect(6,6,488,458,Qt.white)
    p.setPen(QColor("#163842"))
    p.drawText(QRectF(0,12,500,40),Qt.AlignCenter,title)
    for ring in rings:
        p.setBrush(QColor("#edeae2"))
        p.setPen(QPen(QColor("#34464c"),1.6))
        p.drawPolygon(QPolygonF([QPointF(250+s*(a-cx),230-s*(b-cy)) for a,b in ring]))
    g=layout["grade_distribution"]
    p.setPen(QColor("#087664" if g["passed"] else "#a04526"))
    p.drawText(QRectF(0,411,500,46),Qt.AlignCenter,"大 / 中 / 小  "+" / ".join(f"{g['area_share'][k]:.1%}" for k in "PMS"))
    p.restore()
p.end()
assert image.save(str(root/"compare.png"))
