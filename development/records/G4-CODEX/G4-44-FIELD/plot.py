from compare import *
import sys
for j,case in enumerate(sys.argv[1:]):
    folder=root/case/'actual'
    g=json.loads((folder/'geometry.json').read_bytes())
    r=json.loads((folder/'report.json').read_bytes())
    paths=[e['points'] for e in g['edges']]
    print(g['origin_mm'],paths[0][0])
    img=QImage(830,335,QImage.Format_RGB32)
    img.fill(QColor('white'))
    q=QPainter(img);q.setRenderHint(QPainter.Antialiasing)
    q.setPen(QPen(QColor('#112233'),1.5))
    draw(q,paths,10,10,810,315)
    q.end()
    img.save(str(root/f'graph{j}.png'))
