"""Relocate only internal T junctions where independent bends would exceed stock."""
import json
from time import monotonic

import ezdxf
from shapely.geometry import LineString

from curve_machining import (OUT, SRC, LAYER, check, fillet, measure, neighbours,
                             partition, read)


def bend(trial, first, second, branch, dx, dy):
    """Join two tangent spans and transfer their shared endpoint to the branch."""
    i,j,k=first,second,branch
    a,t=trial[i].coords
    assert trial[j].coords[0]==t and trial[k].coords[-1]==t
    b=trial[j].coords[-1]
    arc=list(fillet(a,(t[0]+dx,t[1]+dy),b,114).coords)
    mid=len(arc)//2
    trial[i]=LineString(arc[:mid+1])
    trial[j]=LineString(arc[mid:])
    x,y=arc[mid]
    current=trial[k]
    # Carry the T displacement linearly along the existing side branch.
    vertices=list(current.coords)
    result=[]
    distance=0.
    for n,(u,v) in enumerate(vertices[:-1]):
        if n:
            p,q=vertices[n-1]
            distance+=((u-p)**2+(v-q)**2)**.5
        result.append((u+(x-t[0])*distance/current.length,v+(y-t[1])*distance/current.length))
    trial[k]=LineString(result+[(x,y)])


def proposals(style,lines,base):
    if style=='A':
        # Shift away from P05-06 and into P05-02, whose stock fit margin is
        # only 5.42 mm. Release the previous bow on the branch for area balance.
        trial=lines.copy()
        trial[13]=base[13]
        bend(trial,12,14,13,-16,-20)
        yield 'P05 diagonal',trial
        trial=lines.copy()
        # Transfer area back into 03 across its long side.
        a,b=trial[10].coords
        trial[10]=fillet(a,((a[0]+b[0])/2+23,(a[1]+b[1])/2-3),b,60)
        yield 'P05 upright',trial
        trial=lines.copy()
        # 05 can take a small transfer from 04 without changing the other end.
        trial[7]=LineString(list(trial[7].coords)[::-1])
        bend(trial,5,6,7,-13,-2)
        trial[7]=LineString(list(trial[7].coords)[::-1])
        yield 'P09 upright',trial
    else:
        trial=lines.copy()
        bend(trial,6,7,8,-23,0)
        yield 'P35 upright',trial


def run():
    target=OUT/'joint'
    target.mkdir(exist_ok=False)
    start=monotonic()
    for style in 'AB':
        prior=OUT/'paired'/f'{style}-pair-check.dxf'
        doc=ezdxf.readfile(prior)
        rim,lines,labels=read(doc)
        _,base,_=read(ezdxf.readfile(SRC/prior.name))
        original=partition(rim,base,labels)
        owners=neighbours(base,original)
        log=[]
        for name,candidate in proposals(style,lines,base):
            if monotonic()-start>20:
                raise TimeoutError(name)
            changes={i:s.wkb_hex for i,s in enumerate(candidate) if s.wkb!=lines[i].wkb}
            row=dict(name=name,proposed=changes)
            log.append(row)
            try:
                faces=partition(rim,candidate,labels)
                if neighbours(candidate,faces)!=owners:
                    raise ValueError('owners changed')
            except (AssertionError,ValueError) as exc:
                row['failure']=str(exc) or 'topology'
                continue
            errors={}
            for k in sorted({k for i in changes for k in owners[i]}):
                p=faces[k]
                m=measure(p)
                reasons=m['hard_failures']
                if abs(p.area/original[k].area-1)>.08:
                    reasons.append('sample area guard')
                if reasons:
                    errors[k]=reasons
            row['errors']=errors
            print(style,name,errors)
            if not errors:
                lines[:]=candidate
        for line,entity in zip(lines,[e for e in doc.modelspace() if e.dxf.layer==LAYER],strict=True):
            entity.set_points(line.coords,format='xy')
        doc.saveas(target/prior.name)
        (target/f'{style}-changes.json').write_text(json.dumps(log,indent=2)+'\n',encoding='utf-8')
        report=check(style,target,internal=True)
        print(report['new'])
        (target/f'{style}-readback.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    run()
