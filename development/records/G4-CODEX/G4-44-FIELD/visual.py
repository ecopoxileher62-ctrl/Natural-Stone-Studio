from compare_final import *
from audit import audit
from check import read,load
src=root.parent/'G4-28-CONTROLS/small/input.dxf'
results=[]
for k,(_,digest) in p.references().items():
    seen=set()
    for mode in ['close','balanced','free']:
        base=f'verified/{k}/{mode}'
        item=read(base+'/1')
        req=item['request']
        assert req['custom_sha']==digest and item.get('effective_seed',req['seed'])==43
        assert item['grade_distribution']['passed']
        seen.add(hashlib.sha256(json.dumps(item['seams']).encode()).hexdigest())
        row=audit(base+'/plan',src,[item])
        row['area_share']=item['grade_distribution']['area_share']
        row['refit']=(root/base/'1/before-refit').is_dir()
        results.append(row)
    assert len(seen)==3
(root/'verified.json').write_text(json.dumps(results,indent=2))
img=QImage(1800,1520,QImage.Format_RGB32)
img.fill(QColor('white'))
q=QPainter(img)
q.setRenderHint(QPainter.Antialiasing)
for i,(title,tag) in enumerate([('宁波 · 首次生成','宁波/1'),('宁波 · 重新生成','rerun1/1'),('南京第 25 区 · 首次生成','final/25'),('南京第 25 区 · 局部重新生成','local/25')]):
    a=read(tag)
    x,y=(i%2)*900,(i//2)*760
    label(q,x,y,900,68,title+f"   /   {len(a['faces'])} 块",28)
    q.setPen(QPen(QColor('#17504b'),2))
    draw(q,[f['ring'] for f in a['faces']],x+25,y+78,850,650)
q.end()
img.save(str(root/'field.png'))
img.scaledToWidth(870,Qt.SmoothTransformation).save(str(root/'field-preview.png'))
