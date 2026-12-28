from pathlib import Path
import json
from PySide6.QtGui import QImage,QPainter,QColor,QPen,QPolygonF,QFont
from PySide6.QtCore import Qt,QPointF,QRectF
from PySide6.QtWidgets import QApplication
from nss_app.ui.main_window import install_chinese_font
from nss_app.services import planar
from metrics import metrics,root
app=QApplication([])
install_chinese_font(app)
out=QImage(1380,1710,QImage.Format_RGB32)
out.fill(QColor("#edf1f2"))
p=QPainter(out)
p.setRenderHint(QPainter.Antialiasing)
p.setRenderHint(QPainter.SmoothPixmapTransform)
p.setFont(QFont(app.font().family(),11))
def label(x,y,text):
    p.setPen(QColor("#144652"))
    p.drawText(QRectF(x,y,450,30),Qt.AlignCenter,text)
for i,title in enumerate(("登记原图 · 独立比例","v0.3.5 之前的 G4-51 基线","P1 · 南京第 8 区 · 1800×1200")):
    label(i*460,6,title)
rows={}
refs=planar.references()
for row,s in enumerate("ABCDE"):
    y=45+row*332
    img=QImage(str(refs[s][0]))
    assert not img.isNull()
    img=img.scaled(423,275,Qt.KeepAspectRatio,Qt.SmoothTransformation)
    p.drawImage(230-img.width()//2,y+(275-img.height())//2,img)
    stats=[]
    for col,folder in enumerate((root.parent/"G4-51-SWITCH",root/"final"),1):
        path=folder/s/"standard/8/layout.json"
        data=json.loads(path.read_bytes())
        m=metrics(path)
        stats.append(m)
        rings=[f["ring"] for f in data["faces"]]
        x=col*460
        if col==1:
            xx,yy=zip(*(pt for ring in rings for pt in ring))
            scale=min(425/(max(xx)-min(xx)),260/(max(yy)-min(yy)))
            cx,cy=(min(xx)+max(xx))/2,(min(yy)+max(yy))/2
        p.setBrush(QColor("#fffdf7"))
        p.setPen(QPen(QColor("#293c40"),1.4))
        for ring in rings:
            p.drawPolygon(QPolygonF([QPointF(x+230+scale*(u-cx),y+138-scale*(v-cy)) for u,v in ring]))
        label(x,y+278,f"{s}   邻板比 {m['median']:.2f}    荒料余量 {m['stock_gap']:.1f} mm")
    label(0,y+278,f"{s}   原图邻板比 {stats[0]['ref']:.2f}")
    rows[s]=stats
p.end()
assert out.save(str(root/"compare.png"))
(root/"measured.json").write_text(json.dumps(rows,indent=2))
