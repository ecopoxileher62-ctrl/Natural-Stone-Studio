"""Shared-node feasibility pass, before the registered seam and final CAD gates."""
from collections import defaultdict
import numpy as np
from shapely.geometry import LineString


def redistribute(edges, net, limits, unit, contacts=None):
    from shared_seam_runtime import _owner_is_valid
    from joint_audit_cache import make_audit
    _, audit = make_audit()
    output = list(edges)
    lines = [LineString(e["points"]) for e in edges]
    arms, incident = defaultdict(list), defaultdict(list)
    for i,e in enumerate(edges):
        for node in e["nodes"]:
            arms[node].append(i)
        for owner in e["owners"]:
            incident[owner].append(i)

    def valid(owner):
        return _owner_is_valid(lines, incident, owner, limits, net)

    def adjust(node, owner):
        indices = arms[node]
        if len(indices)!=3 or any(len(edges[i]["owners"])!=2 or
                                  edges[i].get("source_interval") is not None for i in indices):
            return False
        owners = {o for i in indices for o in edges[i]["owners"]}
        if len(owners)!=3:
            return False
        old = {i:lines[i] for i in indices}
        base, weights = {}, {}
        for i,line in old.items():
            xy = base[i] = np.asarray(line.coords)
            t = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]/line.length
            t[-1] = 1.
            if edges[i]["nodes"][0]==node:
                t = 1-t
            weights[i] = (t*t*(3-2*t))[:,None]
        # Only translate shared triple points, tapering the displacement to
        # zero at every opposite endpoint. Never touch source CAD contacts.
        lateral=[i for i in indices if owner in edges[i]["owners"]]
        def offsets():
            for factor in (.025,.055,.1,.16,.22,.32,.42,.52):
                for angle in np.arange(12)*np.pi/6:
                    yield unit*factor*np.array([np.cos(angle),np.sin(angle)])
            if len(lateral)==2:
                a,b=[base[i][-1 if edges[i]["nodes"][0]==node else 0] for i in lateral]
                i=lateral[0]
                origin=base[i][0 if edges[i]["nodes"][0]==node else -1]
                for t in (.5,.4,.6,.3,.7):
                    yield a+t*(b-a)-origin
        for delta in offsets():
            for i in indices:
                lines[i] = LineString(base[i]+weights[i]*delta)
            if all(valid(o) for o in sorted(owners,key=lambda k:k!=owner)) and audit(lines,unit)["ok"]:
                for i in indices:
                    output[i] = dict(output[i],points=np.asarray(lines[i].coords).tolist())
                return True
        for i in indices:
            lines[i] = old[i]
        return False

    def reshape(owner):
        from itertools import combinations
        # Ease adjoining bends together when the immutable CAD side already
        # consumes the corner allowance. Never replace the CAD line itself.
        ids = [i for i in incident[owner] if len(edges[i]["owners"])==2 and len(lines[i].coords)>2]
        for count in range(1,min(3,len(ids))+1):
            for group in combinations(ids,count):
                old = {i:lines[i] for i in group}
                owners = {k for i in group for k in edges[i]["owners"]}
                for strength in (.65,.35,0.):
                    for i,line in old.items():
                        xy=np.asarray(line.coords)
                        a,z=xy[0],xy[-1]
                        t=((xy-a)@(z-a))/((z-a)@(z-a))
                        chord=a+t[:,None]*(z-a)
                        eased=chord+strength*(xy-chord)
                        eased[0],eased[-1]=a,z
                        lines[i]=LineString(eased if strength else [a,z])
                    if all(valid(o) for o in owners) and audit(lines,unit)["ok"]:
                        for i in group:
                            output[i]=dict(output[i],points=np.asarray(lines[i].coords).tolist())
                        return group
                for node in sorted({k for i in incident[owner] for k in edges[i]["nodes"]}):
                    affected = {o for i in arms[node] for o in edges[i]["owners"]}
                    if all(valid(o) for o in owners-affected) and adjust(node,owner):
                        for i in group:
                            output[i]=dict(output[i],points=np.asarray(lines[i].coords).tolist())
                        return group
                for i in group:
                    lines[i]=old[i]
        return ()

    def slide(owner):
        if contacts is None:
            return None
        from joint_select import apply_move
        curves, origin = contacts
        for node in sorted({k for i in incident[owner] for k in edges[i]["nodes"]}):
            ids = arms[node]
            wall = [i for i in ids if output[i].get("source_interval")]
            if len(ids)!=3 or len(wall)!=2:
                continue
            bounds=[]
            for i in wall:
                span,a,z=output[i]["source_interval"]
                bounds.append((span,a,z) if output[i]["nodes"][0]==node else (span,z,a))
            span,current,end=bounds[0]
            if bounds[1][:2]!=bounds[0][:2] or (end-current)*(bounds[1][2]-current)>=0:
                continue
            old={i:lines[i] for i in ids}
            owners={o for i in ids for o in output[i]["owners"]}
            for fraction in (.08,.16,.25,.35,.5,.65,.8):
                for _,_,end in bounds:
                    param=current+fraction*(end-current)
                    trial=apply_move(output,curves,origin,node,param,span)
                    for i in ids:
                        lines[i]=LineString(trial[i]["points"])
                    if all(valid(o) for o in owners) and audit(lines,unit)["ok"]:
                        output[:]=trial
                        return dict(node=node,span=span,to=param)
            for i in ids:
                lines[i]=old[i]
        return None

    moved = []
    for owner in sorted(incident):
        if valid(owner):
            continue
        for node in sorted({n for i in incident[owner] for n in edges[i]["nodes"]}):
            if adjust(node, owner):
                moved.append(node)
                break
        else:
            group=reshape(owner)
            if group:
                moved.append(list(group))
            else:
                contact=slide(owner)
                if contact:
                    moved.append(contact)
    return output, moved


def reverses(points):
    """Detect repeated chord crossings or a sharp local S despite fine sampling."""
    if len(points)<4:
        return False
    xy=np.asarray(points,dtype=float)
    chord=xy[-1]-xy[0]
    length2=chord@chord
    if not length2:
        return True
    offset=(xy-xy[0])@np.array([-chord[1],chord[0]])/length2
    sides=np.sign(offset[abs(offset)>.012])
    if np.count_nonzero(np.diff(sides))>=2:
        return True
    v=np.diff(xy,axis=0)
    v=v[np.linalg.norm(v,axis=1)>1.e-8]
    turn=np.diff(np.unwrap(np.arctan2(v[:,1],v[:,0])))
    # Ignore a single continuous bend regardless of orientation.
    return float(np.abs(turn).sum()-abs(turn.sum()))>np.deg2rad(100)


def ease_reversals(edges,style,limits,net,unit,unresolved):
    from collections import Counter
    from shared_seam_runtime import thresholds, try_choices, seam_quality
    from planar_joint import profile_arcs, shoulders
    from itertools import chain
    from joint_audit_cache import make_audit
    _, audit = make_audit()
    output=list(edges)
    lines=[LineString(e["points"]) for e in edges]
    rules=thresholds(style)
    incident=defaultdict(list)
    for i,e in enumerate(edges):
        for k in e["owners"]:
            incident[k].append(i)
    from field_limits import GRADER
    from grade_bands import evaluate_area_share
    from shared_seam_runtime import _owner_shape

    def measure(owner):
        face = _owner_shape(tuple(lines[k] for k in incident[owner]), True)[0]
        if face is None:
            return None
        grade = GRADER.classify("sample",face).grade
        return ("Grade."+grade.value,face.area) if grade is not None else None

    def passes(parts):
        if not parts or None in parts.values():
            return False
        totals=Counter()
        for key,area in parts.values():
            totals[key]+=area
        total=sum(totals.values())
        return evaluate_area_share({k:v/total for k,v in totals.items()})["passed"]

    areas=None
    changes=[]
    for i,e in enumerate(edges):
        if len(e["owners"])!=2 or e.get("source_interval") is not None or not reverses(e["points"]):
            continue
        if areas is None:
            areas={o:measure(o) for o in incident}
        pts=e["points"]
        before=seam_quality.seam_metrics(pts,rules,style)
        choices=chain(profile_arcs(pts,rules),shoulders(pts,rules))
        previous=lines[i]
        result,change,_=try_choices((c for c in choices if not reverses(c["points"])),
            lines,incident,i,e,before,rules,style,limits,net,True,Counter())
        if result is None or not audit(lines,unit)["ok"]:
            lines[i]=previous
            continue
        updated=areas.copy()
        updated.update({o:measure(o) for o in e["owners"]})
        if passes(areas) and not passes(updated):
            lines[i]=previous
            continue
        areas=updated
        output[i]=dict(e,points=result)
        changes.append(change)
        unresolved[:]=[r for r in unresolved if r["edge"]!=i]
    return output,changes
