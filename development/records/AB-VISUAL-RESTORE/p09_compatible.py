"""Reserve enough turns on each outer arc for the actual frozen CAD ring cuts."""
from collections import Counter, defaultdict
from ring_edges import ring_groups
from math import dist
import json
from time import monotonic

from shapely import from_wkb
from shapely.geometry import Point
from p09_sectors import (DEST, arc, geometry, corners, skeleton, edges, sectors, dims,
                         sites, geometry_metrics, measure, closed, EPS, union_all)
from p09_curves import (context, min_angle, fit_branch, recover)


def compatible_cost(events,length,starts):
    # Add a separated dummy interior corner. Its two long legs prevent any
    # merger across the unknown interior chain. Deduct only that dummy.
    total=length+1000
    extended=events+[(length,90.,None),(length+500,90.,None)]
    def groups_at(index):
        shift=extended[index][0]
        ring=[((s-shift)%total,t,p) for s,t,p in extended[index:]+extended[:index]]
        groups=geometry._cluster_convex_turns(ring,total,140.)
        return sum(sum(t for _,t,_ in g)+1e-12>=.15 for g in groups)-1
    return max(groups_at(index) for index in [0,*starts])


def outer_arcs(parent,pts,forbidden,background):
    n=len(pts)
    nodes=[p for s in background for p in (s.coords[0],s.coords[-1])]
    clear=[min(dist(p,q) for q in nodes) for p in pts]
    junctions={i for i,d in enumerate(clear) if d<.001}
    # Select real endpoints from the turn groups and nearby existing samples.
    # No endpoint at a junction, including junctions outside this pair.
    candidates=set(sites(parent,pts,forbidden))
    for g in ring_groups(parent):
        candidates.update(pts.index(x[2]) for x in (g[0],g[-1]))
    candidates.update(range(0,n,7))
    candidates={i for i in candidates if clear[i]>=48 and min(dist(pts[i],q) for q in forbidden)>=48}
    turns,_=geometry._vertex_turns(pts)
    lengths=[dist(pts[i],pts[(i+1)%n]) for i in range(n)]
    result={}
    tested=0
    for i in sorted(candidates):
        events=[(0.,90.,pts[i])]
        starts=[]
        s=0
        for d in range(1,n):
            j=(i+d)%n
            s+=lengths[j-1]
            if s>1150:
                break
            if j in candidates and s>=465:
                tested+=1
                if tested>20000:
                    raise RuntimeError('arc budget')
                c=compatible_cost(events,s,starts)
                if c<=7:
                    result[i,j]=c,s
            if j in junctions:
                starts.append(len(events))
            events.append((s,turns[j][1],pts[j]))
    return result,tested,sorted(junctions)


def layouts(costs,n):
    nxt=defaultdict(list)
    back=defaultdict(list)
    for i,j in costs:
        nxt[i].append(j)
        back[j].append(i)
    for (e,a),(k,_) in costs.items():
        if k>6:
            continue
        for b in nxt[a]:
            for d in back[e]:
                if not 0<(b-a)%n<(d-a)%n<(e-a)%n:
                    continue
                for c in nxt[b]:
                    if (c,d) in costs and (b-a)%n<(c-a)%n<(d-a)%n:
                        yield [a,b,c,d,e]

def propose(parent,pts,costs):
    paths=list(layouts(costs,len(pts)))
    def score(path):
        arcs=[costs[u,v][1] for u,v in zip(path,path[1:]+path[:1])]
        return sum((v-780)**2 for v in arcs)
    ordered=sorted(paths,key=score)
    return ordered[:1200],len(ordered)


def shortlist(parent,pts,paths,start,log):
    pool=[]
    for path in paths:
        if monotonic()-start>22:
            break
        nodes=skeleton(parent,pts,path)
        lines=edges(pts,path,nodes)
        angle=min_angle(pts,path,lines)
        if angle<45:
            log['angle']+=1
            continue
        faces=sectors(pts,path,nodes)
        if not all(f.is_valid for f in faces):
            log['invalid']+=1
            continue
        sizes=list(map(dims,faces))
        if any(w<200 or ratio>2.6 for w,ratio in sizes):
            log['width_aspect']+=1
            continue
        metrics=geometry_metrics(lines)
        if metrics['longest_run_mm']['10']>720 or metrics['added_length_mm']>=3180:
            log['seams']+=1
            continue
        log['preliminary']+=1
        priority=metrics['added_length_mm']+.55*metrics['longest_run_mm']['10']-angle*2
        pool.append((priority,path,nodes))
    return sorted(pool)


def run():
    parent,pts,fixed,rim,prior,p05,amp,bg=context()
    start=monotonic()
    forbid=[q for s in rim+fixed for q in [s.coords[0],s.coords[-1]]]
    costs,examined,junctions=outer_arcs(parent,pts,forbid,bg)
    paths,total=propose(parent,pts,costs)
    log=Counter()
    pool=shortlist(parent,pts,paths,start,log)
    print(examined,total,len(paths),log)
    reports=[]
    rejected=[]
    for score,path,nodes in pool:
        if len(reports)>=6 or monotonic()-start>55:
            break
        # Never tweak an existing junction. Require a different arrangement.
        if any(sum(i!=j for i,j in zip(row['path'],path))<2 for row in reports):
            continue
        faces=sectors(pts,path,nodes)
        errors=[m['hard_failures'] for m in map(measure,faces) if m['hard_failures']]
        if errors:
            rejected.append(dict(path=path,errors=errors))
            continue
        anchors=[f.representative_point() for f in faces+list(p05.values())]
        lines=edges(pts,path,nodes)
        variants=[]
        for i in sorted(range(5),key=lambda j:-lines[j].length):
            opt=fit_branch(lines[i],faces[i-1],faces[i],amp[i])
            if opt.equals(lines[i]):
                continue
            trial=lines.copy()
            trial[i]=opt
            test=recover(rim,trial+fixed,11,anchors)
            fail=[m['hard_failures'] for m in (measure(test[j]) for j in [i,(i-1)%5]) if m['hard_failures']]
            if min_angle(pts,path,trial)<45:
                fail.append(['joint angle'])
            variants.append(dict(i=i,errors=fail,wkb=opt.wkb_hex))
            if not fail:
                lines=trial
        local=recover(rim,lines+fixed,11,anchors)
        full=recover(bg,lines+fixed,132,anchors)
        machine=geometry_metrics(lines)
        errors=[(mode,k+1,m['hard_failures']) for mode,parts in [('local',local),('full',full)]
                for k,m in enumerate(map(measure,parts)) if m['hard_failures']]
        assert all(f.equals(v) for f,v in zip(local[5:],p05.values(),strict=True))
        assert all(f.symmetric_difference(g).area<EPS for f,g in zip(local,full,strict=True))
        assert union_all(local[:5]).symmetric_difference(parent).area<EPS
        report=dict(path=path,seams=[s.wkb_hex for s in lines],anchors=[list(p.coords[0]) for p in anchors],
                    min_angle=min_angle(pts,path,lines),variants=variants,errors=errors,stats=machine,
                    accepted=[v['i'] for v in variants if not v['errors']])
        reports.append(report)
        print(path,report['accepted'],errors,machine['longest_run_mm'],round(machine['added_length_mm']),round(report['min_angle']))
    out=dict(arc_tests=examined,source_junctions=junctions,compatible_arcs=len(costs),cycle_count=total,
             filter_counts=dict(log),rejected=rejected,readback=reports)
    (DEST/'compatible.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    run()
