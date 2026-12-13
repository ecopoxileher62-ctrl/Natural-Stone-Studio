"""Restore the original construction chord only on an incompatible curved branch."""
from time import monotonic
import json
from shapely import from_wkb
from shapely.geometry import Point
from p09_curves import DEST, context, lines_of, recover, measure, geometry_metrics, min_angle


def restore():
    parent,pts,fixed,rim,prior,p05,amplitudes,background=context()
    bases={tuple(c['path']):c for c in json.loads((DEST/'search.json').read_bytes())['candidates']}
    rows=[]
    start=monotonic()
    for row in json.loads((DEST/'curves.json').read_bytes())['cases']:
        if monotonic()-start>15:
            raise TimeoutError('rollback')
        changed=lines_of(bases[tuple(row['path'])])
        lines=list(map(from_wkb,row['seams']))
        restored=set()
        for label,i,_ in row['errors']:
            restored.update(j for j in ((i-1)%5,i%5) if j in row['accepted'])
        for i in restored:
            lines[i]=changed[i]
        anchors=[Point(pt) for pt in row['anchors']]
        pair=recover(rim,lines+fixed,11,anchors)
        whole=recover(background,lines+fixed,132,anchors)
        stats=geometry_metrics(lines)
        errors=[(layer,i+1,checks['hard_failures']) for layer,faces in [('pair',pair),('overlay',whole)]
                for i,f in enumerate(faces) for checks in [measure(f)] if checks['hard_failures']]
        rows.append(dict(path=row['path'],seams=[s.wkb_hex for s in lines],restored=sorted(restored),
                         anchors=row['anchors'],errors=errors,stats=stats,min_angle=min_angle(pts,row['path'],lines)))
        print(row['path'],restored,errors,stats)
    (DEST/'restored.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    restore()
