"""Move too-close wall nodes within their own native CAD intervals."""
import numpy as np
from shapely.geometry import LineString


def separate(edges,curves,origin,unit,net,rules,style,unresolved):
    from junctions import audit, ALIGNED
    from joint_select import apply_move
    from shared_seam_runtime import seam_quality
    import regions

    def check(graph):
        return audit([LineString(e["points"]) for e in graph],unit)

    report=check(edges)
    if report["ok"] or report["four"] or report["intersections"]:
        return edges,[]
    slides=[]
    while report["near"]:
        accepted=False
        for a,b,*_ in report["near"]:
            for pt,other in ((a,b),(b,a)):
                walls=[]
                for e in edges:
                    if e.get("source_interval"):
                        for j,k in enumerate(e["nodes"]):
                            if tuple(e["points"][-j])==tuple(pt):
                                walls.append((k,e["source_interval"],j))
                if len(walls)!=2 or walls[0][1][0]!=walls[1][1][0]:
                    continue
                node=walls[0][0]
                seam=next(i for i,e in enumerate(edges) if node in e["nodes"] and len(e["owners"])==2)
                for _,ref,j in walls:
                    span=ref[0]
                    start,end=ref[j+1],ref[2-j]
                    def position(f):
                        return np.asarray(curves[span].at(start+f*(end-start)))-origin
                    if np.linalg.norm(position(.98)-other)<=ALIGNED*unit:
                        continue
                    lo,hi=0.,.98
                    for _ in range(24):
                        mid=(lo+hi)/2
                        if np.linalg.norm(position(mid)-other)>ALIGNED*unit:
                            hi=mid
                        else:
                            lo=mid
                    param=start+hi*(end-start)
                    trial=apply_move(edges,curves,origin,node,param,span)
                    side=edges[seam]["nodes"].index(node)
                    xy=np.asarray(edges[seam]["points"])
                    z=xy[:,0]+1j*xy[:,1]
                    base=z[-1 if side==0 else 0]
                    target=position(hi)
                    zz=base+(z-base)*(complex(*target)-base)/(z[-side]-base)
                    line=np.column_stack((zz.real,zz.imag)).tolist()
                    line[-side]=target.tolist()
                    line[side-1]=xy[side-1].tolist()
                    trial[seam]["points"]=line
                    m=seam_quality.seam_metrics(line,rules,style)
                    prior=seam_quality.seam_metrics(xy,rules,style)
                    if not set(m["failures"]).issubset(prior["failures"]):
                        continue
                    if any(regions.stone([LineString(e["points"]) for e in trial if owner in e["owners"]])["hard"]
                           for owner in trial[seam]["owners"]):
                        continue
                    new=check(trial)
                    if new["four"] or new["intersections"] or len(new["near"])>=len(report["near"]):
                        continue
                    for item in unresolved:
                        if set(item["owners"])==set(trial[seam]["owners"]):
                            item.update(start_mm=list(line[0]),failures=m["failures"],
                                straight_run_mm=m["straight_run"]["length_mm"],
                                straight_run_limit_mm=m["straight_run_limit_mm"],
                                bow_ratio=m["bow"]["bow_ratio"])
                    unresolved[:]=[d for d in unresolved if d["failures"]]
                    slides.append(dict(node=node,span=span,to=param))
                    report,edges=new,trial
                    accepted=True
                    break
                if accepted:break
            if accepted:break
        if not accepted:break
    return edges,slides
