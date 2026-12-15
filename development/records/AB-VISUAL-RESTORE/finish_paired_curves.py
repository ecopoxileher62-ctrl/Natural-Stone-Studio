"""One shared tangent allowance for the staggered P09 junction and its branch."""
import json
from shutil import copyfile
from time import monotonic

import ezdxf
from shapely.geometry import LineString

from balance_curves import stagger
from curve_machining import (OUT, SRC, LAYER, check, measure, read, neighbours,
                             partition, interpolated)
from ring_edges import WINDOW


def run():
    target=OUT/'preflight'
    target.mkdir(exist_ok=False)
    for name in ('B-pair-check.dxf','B-readback.json'):
        copyfile(OUT/'joint'/name,target/name)
    path='A-pair-check.dxf'
    doc=ezdxf.readfile(OUT/'balanced'/path)
    rim,prior,labels=read(doc)
    _,base,_=read(ezdxf.readfile(SRC/path))
    trial=prior.copy()
    start=monotonic()
    stagger(trial,base)
    # Share the transition extent between the two incident arcs. Keep the
    # existing 14 intervals and endpoint tangents. Rebuild the middle tangent.
    pts=list(trial[1].coords)
    assert len(pts)==30
    ratio=(WINDOW/2)/LineString(pts[-15:]).length
    assert 0<ratio<1
    pts[-15:]=[interpolated(pts[-1],p,ratio) for p in pts[-15:]]
    trial[1]=LineString(pts)
    original=partition(rim,base,labels)
    faces=partition(rim,trial,labels)
    assert neighbours(base,original)==neighbours(trial,faces)
    errors={}
    for k,p in faces.items():
        reasons=measure(p)['hard_failures']
        if abs(p.area/original[k].area-1)>.08:
            reasons.append('sample area guard')
        if reasons:
            errors[k]=reasons
    if monotonic()-start>10:
        raise TimeoutError('single P09 construction')
    print('P09',errors)
    changes={i:s.wkb_hex for i,s in enumerate(trial) if prior[i].wkb!=s.wkb}
    (target/'A-changes.json').write_text(json.dumps(dict(proposed=changes,errors=errors,
          ratio=ratio,accepted=not errors),indent=2)+'\n',encoding='utf-8')
    if not errors:
        for line,entity in zip(trial,[e for e in doc.modelspace() if e.dxf.layer==LAYER],strict=True):
            entity.set_points(line.coords,format='xy')
        doc.saveas(target/path)
    else:
        copyfile(OUT/'balanced'/path,target/path)
    report=check('A',target,internal=True)
    print(report['new'])
    (target/'A-readback.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    run()
