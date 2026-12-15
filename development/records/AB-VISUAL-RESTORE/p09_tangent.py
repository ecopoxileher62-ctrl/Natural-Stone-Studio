"""One tangent transition across the two internal P09 connectors, T points pinned."""
from math import dist
from time import monotonic
import json
from shapely import from_wkb
from shapely.geometry import LineString, Point

from curve_machining import interpolated, turn, geometry_metrics
from p09_curves import DEST, context, recover, min_angle, measure, headroom


def run():
    parent,pts,fixed,rim,prior,p05,amp,bg=context()
    row=json.loads((DEST/'shoulders.json').read_bytes())
    assert not row['errors']
    start=monotonic()
    lines=list(map(from_wkb,row['seams']))
    anchors=list(map(Point,row['anchors']))
    initial=recover(rim,lines+fixed,11,anchors)
    a,b=lines[5].coords
    c=lines[6].coords[-1]
    assert lines[6].coords[0]==b
    # Smooth the change of direction on the side with available curved length.
    # The Bezier control lies on the extension of the outgoing segment.
    reach=.41*headroom(initial[1],b)
    control=interpolated(b,c,-reach/dist(b,c))
    entry=interpolated(control,a,reach/dist(control,a))
    points=[interpolated(interpolated(entry,control,i/24),interpolated(control,b,i/24),i/24)
            for i in range(24)]
    lines[5]=LineString([a,*points,b])
    local=recover(rim,lines+fixed,11,anchors)
    full=recover(bg,lines+fixed,132,anchors)
    errors=[(mode,i+1,m['hard_failures']) for mode,faces in [('local',local),('full',full)]
            for i,m in enumerate(map(measure,faces)) if m['hard_failures']]
    angle=min_angle(pts,row['path'],lines)
    metrics=geometry_metrics(lines)
    drift=max(abs(x.area/y.area-1) for x,y in zip(local,initial))
    if angle<45 or drift>.08 or metrics['longest_run_mm']['5']>row['stats']['longest_run_mm']['5']:
        errors.append('shape guard')
    report=dict(row,seams=[s.wkb_hex for s in lines],errors=errors,stats=metrics,
                before_turn=turn(a,b,c),after_turn=turn(points[-1],b,c),min_angle=angle,
                max_area_drift=drift)
    assert all(f.equals(g) for f,g in zip(local[5:],p05.values()))
    assert monotonic()-start<10
    (DEST/'tangent.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(errors,angle,drift,metrics,report['before_turn'],report['after_turn'])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    run()
