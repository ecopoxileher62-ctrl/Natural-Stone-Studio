"""Move a machining endpoint along an existing P09 boundary, never move the rim."""
import json
from math import sin,cos,radians,dist
from time import monotonic
from shapely.geometry import LineString,Point
from shapely import from_wkb

from export_p09 import selected, DEST, PAIR
from p09_curves import context, recover, min_angle
from p09_stock_loss import HERE, FIXTURE, evaluate
from curve_machining import geometry_metrics, measure, neighbours, read, partition
import ezdxf


def fixture():
    parent,pts,fixed,rim,prior,p05,amp,bg=context()
    row=selected()
    ref,all_lines,labels=read(ezdxf.readfile(DEST/PAIR))
    named=partition(ref,all_lines,labels)
    lines=list(map(from_wkb,row['seams']))
    names=[f'P09-R{i:02}' for i in range(1,6)]
    anchors=[labels[k] for k in names]+[labels[k] for k in p05]
    return pts,fixed,rim,bg,row['path'],lines,names,anchors,named


def rotate_about_end(line,point):
    start,end=map(lambda q:complex(*q),(line.coords[0],line.coords[-1]))
    scale=(complex(*point)-end)/(start-end)
    coords=[end+(complex(*q)-end)*scale for q in line.coords[1:-1]]
    return LineString([point,*[(v.real,v.imag) for v in coords],line.coords[-1]])


def inspect(fx,path,lines):
    pts,fixed,rim,bg,_,original,names,anchors,named=fx
    pair=recover(rim,lines+fixed,11,anchors)
    full=recover(bg,lines+fixed,132,anchors)
    assert neighbours(lines,dict(zip(names,pair[:5])))==neighbours(original,named)
    assert all(a.equals(b) for a,b in zip(pair[5:],(p for k,p in named.items() if k.startswith('P05'))))
    errors=[]
    measurements={}
    for i,k in enumerate(names):
        p=pair[i]
        q=full[i]
        delta=p.area/named[k].area-1
        if abs(delta)>.08:
            errors.append((k,'area drift'))
        assert p.symmetric_difference(q).area<.001
        rows=[measure(g) for g in (p,q)]
        losses=[evaluate(g,*FIXTURE) for g in (p,q)]
        for m,v in zip(rows,losses):
            errors.extend((k,e) for e in m['hard_failures'])
            if not v['continuous_fit']:
                errors.append((k,'net stock'))
        measurements[k]=dict(area_delta=delta,fixture=losses[-1],edges=[
            [m['effective_edges'],m['circular_edges']] for m in rows])
    angle=min_angle(pts,path,lines)
    if angle<45:
        errors.append(('P09','junction angle'))
    return dict(path=path,seams=[s.wkb_hex for s in lines],errors=errors,angle=angle,
                stats=geometry_metrics(lines),measurements=measurements)


def run():
    fx=fixture()
    pts,_,_,bg,path,lines,_,_,named=fx
    r05=named['P09-R05']
    ref=evaluate(r05,0,0)
    angle=radians(ref['angle_deg'])
    def support(q):
        return -sin(angle)*q[0]+cos(angle)*q[1]
    limit=max(map(support,r05.exterior.coords))-evaluate(r05,*FIXTURE)['usable_mm'][1]
    assert abs(support(lines[4].coords[0])-min(map(support,r05.exterior.coords)))<1e-6
    # Select the first feasible stored vertex plus subsequent outer events,
    # never insert or shift reference vertices or interior nodes.
    start=monotonic()
    log=[]
    for i in range(path[4]+1,path[0]):
        if support(pts[i])<limit:
            continue
        if len(log)>=6 or monotonic()-start>=30:
            break
        if min(dist(pts[i],s.coords[n]) for s in bg for n in (0,-1))<48:
            continue
        trial=lines.copy()
        trial[4]=rotate_about_end(lines[4],pts[i])
        result=inspect(fx,path[:4]+[i],trial)
        log.append(result)
        stock=result['measurements']['P09-R05']['fixture']
        print(i,result['errors'],round(stock['slack_mm'],2),stock['manifest_fit'],
              round(result['angle'],2),round(result['measurements']['P09-R04']['area_delta'],3))
        if not result['errors'] and stock['manifest_fit']:
            break
    (HERE/'support.json').write_text(json.dumps(log,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    run()
