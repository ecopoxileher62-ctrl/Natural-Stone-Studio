"""Hold the original R01/R02 landing and transfer area using the branch shoulder."""
from time import monotonic
import json
from shapely import from_wkb

from p09_support import fixture, inspect
from p09_stock_loss import HERE
from p09_shoulders import shoulder
from p09_curves import recover, headroom


def run():
    fx=fixture()
    _,fixed,rim,_,_,_,names,anchors,named=fx
    row=json.loads((HERE/'left.json').read_bytes())[0]
    path=row['path']
    lines=list(map(from_wkb,row['seams']))
    start=monotonic()
    # Solve the signed-area transfer using the actual shoulder profile.
    initial=recover(rim,lines+fixed,11,anchors)
    line=lines[1]
    reach=.73*headroom(initial[1],line.coords[0])
    def area(h):
        arm=shoulder(line,reach,h)
        a,b=arm.coords[0]
        coords=[(x-a,y-b) for x,y in arm.coords]
        return -sum(x*v-y*u for (x,y),(u,v) in zip(coords,coords[1:]))/2
    old=initial[0].area
    flat=lines.copy()
    flat[1]=shoulder(line,reach,0)
    flat_area=recover(rim,flat+fixed,11,anchors)[0].area
    shift=(flat_area-1.06*named[names[0]].area)/area(1)
    lines[1]=shoulder(line,reach,shift)
    result=inspect(fx,path,lines)
    result.update(shoulder_mm=reach,shift_mm=shift,area_before_mm2=old,flat_area_mm2=flat_area)
    assert monotonic()-start<10
    (HERE/'transfer.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(path,shift,result['errors'],result['stats'],[(k,round(m['area_delta'],3)) for k,m in result['measurements'].items()])


if __name__=='__main__':
    run()
