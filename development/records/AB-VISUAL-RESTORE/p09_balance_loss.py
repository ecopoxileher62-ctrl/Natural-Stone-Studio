"""Balance R01 and R02 via the nearest rim sample covering the measured excess."""
from math import dist
import json
from time import monotonic
from shapely import from_wkb

from p09_support import fixture, inspect, rotate_about_end
from p09_stock_loss import HERE


def run():
    fx=fixture()
    pts,fixed,_,bg,_,_,names,_,named=fx
    log=json.loads((HERE/'left.json').read_bytes())
    initial=log[0]
    assert initial['errors']==[['P09-R01','area drift']]
    path=initial['path'].copy()
    lines=list(map(from_wkb,initial['seams']))
    x,y=lines[1].coords[0]
    u,v=lines[1].coords[-1]
    # Leave a 1 percentage point area reserve below the previous 8% cap.
    required=(initial['measurements'][names[0]]['area_delta']-.07)*named[names[0]].area
    start=monotonic()
    for i in range(path[1]-1,0,-1):
        a,b=pts[i]
        area=((b-y)*(u-x)-(a-x)*(v-y))/2
        if area>=required:
            path[1]=i
            lines[1]=rotate_about_end(lines[1],pts[i])
            break
    result=inspect(fx,path,lines)
    result.update(transfer_target_mm2=required,estimated_transfer_mm2=area)
    assert monotonic()-start<10
    (HERE/'balanced.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(path,result['errors'],result['stats'],[(k,round(m['area_delta'],3)) for k,m in result['measurements'].items()])


if __name__=='__main__':
    run()
