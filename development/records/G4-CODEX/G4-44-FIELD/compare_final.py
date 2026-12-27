from field import *
import os
os.environ['QT_QPA_PLATFORM']='offscreen'
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage,QPainter,QPen,QColor,QFont,QPainterPath
from PySide6.QtCore import QRectF,Qt
app=QApplication([])
from PySide6.QtGui import QFontDatabase
QFontDatabase.addApplicationFont("C:/Windows/Fonts/msyh.ttc")
def draw(q,paths,x,y,w,h):
 pts=[pt for path in paths for pt in path]
 l,b=map(min,zip(*pts));r,t=map(max,zip(*pts))
 s=min(w/(r-l),h/(t-b))
 for path in paths:
    obj=QPainterPath()
    for j,(u,v) in enumerate(path):
        (obj.moveTo if j==0 else obj.lineTo)(x+(w-(r-l)*s)/2+(u-l)*s,y+(h-(t-b)*s)/2+(t-v)*s)
    q.drawPath(obj)
def label(q,x,y,w,h,text,size=21,color='#203d40'):
 q.setPen(QColor(color))
 font=QFont('Microsoft YaHei')
 font.setPixelSize(size)
 q.setFont(font)
 q.drawText(QRectF(x,y,w,h),Qt.AlignCenter,text)
if __name__=='__main__':
 img=QImage(2160,2440,QImage.Format_RGB32)
 img.fill(QColor('#eef3f2'))
 q=QPainter(img)
 q.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
 for j,title in enumerate(('登记原图','更贴近意向图','均衡','更多自然变化')):
    label(q,540*j,0,540,68,title,30)
 for i,k in enumerate('ABCDE'):
    y=68+i*472
    q.fillRect(8,y,2144,462,QColor('white'))
    ref=QImage(str(p.references()[k][0]))
    s=min(505/ref.width(),383/ref.height())
    w,h=ref.width()*s,ref.height()*s
    q.drawImage(QRectF((540-w)/2,y+14+(383-h)/2,w,h),ref)
    label(q,8,y+401,524,50,k+'   /   12 ㎡    ·    种子 43',24)
    for j,mode in enumerate(('close','balanced','free'),1):
        f=root/'verified'/k/mode/'1/layout.json'
        a=json.loads(f.read_bytes())
        g=a['grade_distribution']
        x=j*540
        q.setPen(QPen(QColor('#172829'),1.65))
        draw(q,[v['ring'] for v in a['faces']],x+18,y+14,504,383)
        ratios=' / '.join(f"{g['area_share'][z]*100:.1f}" for z in 'PMS')
        label(q,x,y+401,540,50,f"{len(a['faces'])} 块    {ratios} %   ·   偏差 {len(a['deviations'])}",20,'#1a6058' if g['passed'] else '#aa4a28')
 q.end()
 img.save(str(root/'ABCDE.png'))
 for i,k in enumerate('ABCDE'):
    panel=QImage(2160,540,QImage.Format_RGB32)
    painter=QPainter(panel)
    painter.drawImage(0,0,img.copy(0,0,2160,68))
    painter.drawImage(0,68,img.copy(0,68+i*472,2160,472))
    painter.end()
    panel.save(str(root/f'{k}.png'))
 img.scaledToWidth(1230,Qt.SmoothTransformation).save(str(root/'overview.png'))


