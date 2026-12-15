"""Calculate a P09-R05 support line subject to the net stock width."""
import json
from math import atan2, acos, sin, cos, dist
from time import monotonic
from shapely.geometry import LineString

from p09_stock_loss import HERE, usable, FIXTURE
from p09_support import fixture, inspect, rotate_about_end
from p09_shoulders import shoulder
from curve_machining import interpolated


def construct(fx,index,rise,spare):
    pts,_,_,_,path,base,_,_,named=fx
    trial=base.copy()
    a,b=pts[index],base[4].coords[0]
    old=base[0].coords[-1]
    target=usable(*FIXTURE)[1]-spare
    angle=atan2(b[1]-a[1],b[0]-a[0])+acos(target/dist(a,b))
    # Intersect the new support line through a with a horizontal through X'.
    y=old[1]+rise
    x=a[0]-(y-a[1])*sin(angle)/cos(angle)
    node=(x,y)
    trial[0]=shoulder(LineString([a,node]),16.,.85,118.,15.)
    trial[1]=LineString(list(rotate_about_end(LineString(list(base[1].coords)[::-1]),node).coords)[::-1])
    # Respect the original tangent into the unmodified central connector.
    end=base[5].coords[-1]
    next_point=base[6].coords[-1]
    reach=min(57.4,dist(node,end)*.42)
    ctrl=interpolated(end,next_point,-reach/dist(end,next_point))
    entry=interpolated(ctrl,node,min(.90,reach/dist(ctrl,node)))
    trial[5]=LineString([node,*[interpolated(interpolated(entry,ctrl,t),interpolated(ctrl,end,t),t)
                               for t in (i/24 for i in range(24))],end])
    return [index,*path[1:]],trial


def run():
    fx=fixture()
    start=monotonic()
    log=[]
    # Transfer the area between 01 and 02 according to actual arc endpoints.
    # Both points are existing samples away from the frozen three-way node.
    for index,rise in [(585,38.),(586,38.)]:
        path,trial=construct(fx,index,rise,2.)
        if monotonic()-start>=30:
            raise TimeoutError(index)
        row=inspect(fx,path,trial)
        log.append(row)
        print(index,row['errors'],round(row['angle'],1),row['stats']['longest_run_mm'])
        print([(k,round(m['area_delta'],3),round(m['fixture']['slack_mm'],1),m['fixture']['manifest_fit'],
               m['edges']) for k,m in row['measurements'].items()])
        if not row['errors']:
            break
    (HERE/'left.json').write_text(json.dumps(log,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    run()
