"""Fit area shares by moving triple nodes and native-curve contacts."""
from collections import defaultdict
import numpy as np
from shapely.geometry import LineString


def fit(edges, unresolved, style, rules, unit, net, limits, target, contacts=None):
    from field_limits import GRADER
    from shared_seam_runtime import _owner_is_valid, _owner_shape, seam_quality
    from junctions import audit
    from grade_bands import evaluate_area_share, SPEC_AREA_TOLERANCE

    output = list(edges)
    lines = [LineString(e["points"]) for e in edges]
    arms, incident = defaultdict(list), defaultdict(list)
    for i,e in enumerate(edges):
        for k in e["nodes"]:
            arms[k].append(i)
        for k in e["owners"]:
            incident[k].append(i)

    def measure(k,network=None):
        face = _owner_shape(tuple((network if network is not None else lines)[j] for j in incident[k]), True)[0]
        grade = GRADER.classify("sample",face).grade
        return np.array([face.area if grade.value == g else 0. for g in target])

    if not all(_owner_is_valid(lines,incident,k,limits,net) for k in incident):
        return edges,[]
    areas = {k:measure(k) for k in incident}
    total = sum(areas.values()).sum()
    shares = sum(areas.values())/total
    goal = np.array(list(target.values()))
    def cost(s):
        report = evaluate_area_share({"Grade."+g:q for g,q in zip(target,s)},style,target=target)
        if report["passed"]:
            return 0.
        if fine:
            bounds = np.array([SPEC_AREA_TOLERANCE[g] for g in target])
            return np.linalg.norm(s-np.clip(s,*bounds.T)) + .02*np.linalg.norm(s-goal)
        return np.linalg.norm(s-goal)
    pending = {r["edge"]:r for r in unresolved}
    changes = []
    fine = False
    for step,factor in enumerate((.14,.07,.035,.015,.0075,.12,.06,.03,.015,.005,.002)):
        if step == 5:
            if not changes or not cost(shares) or cost(shares) > .10:
                break
            fine = True
        if factor < .03 and cost(shares) > .10:
            break
        for node, indices in arms.items():
            if not cost(shares):
                break
            if len(indices)!=3 or any(len(edges[i]["owners"])!=2 or
                                      edges[i].get("source_interval") is not None for i in indices):
                continue
            owners = sorted({k for i in indices for k in edges[i]["owners"]})
            if len(owners)!=3:
                continue
            old = {i:lines[i] for i in indices}
            weights = {}
            for i in indices:
                xy = np.asarray(old[i].coords)
                t = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]/old[i].length
                if edges[i]["nodes"][0]==node:
                    t = 1-t
                t[0],t[-1] = (1,0) if edges[i]["nodes"][0]==node else (0,1)
                weights[i] = (t*t*(3-2*t))[:,None]
            best = None
            score = cost(shares)
            for angle in np.arange(8)*np.pi/4:
                shift = unit*factor*np.array([np.cos(angle),np.sin(angle)])
                for i in indices:
                    lines[i] = LineString(np.asarray(old[i].coords)+weights[i]*shift)
                if not all(_owner_is_valid(lines,incident,k,limits,net) for k in owners):
                    continue
                trial = {k:measure(k) for k in owners}
                new = shares + sum(trial[k]-areas[k] for k in owners)/total
                if cost(new)>=score-1.e-9:
                    continue
                metrics = {i:seam_quality.seam_metrics(list(lines[i].coords),rules,style) for i in indices}
                if any(not m["passed"] and (i not in pending or
                       not set(m["failures"]).issubset(pending[i]["failures"])) for i,m in metrics.items()):
                    continue
                if not audit(lines,unit)["ok"]:
                    continue
                score = cost(new)
                best = new,trial,metrics,{i:lines[i] for i in indices}
                if not score:
                    break
            for i in indices:
                lines[i] = old[i]
            if best is None:
                continue
            shares,trial,metrics,chosen = best
            areas.update(trial)
            for i,line in chosen.items():
                lines[i] = line
                output[i] = dict(output[i],points=np.asarray(line.coords).tolist())
                m = metrics[i]
                if m["passed"]:
                    pending.pop(i,None)
                else:
                    pending[i] = dict(pending[i],start_mm=output[i]["points"][0],
                                      failures=m["failures"],straight_run_mm=m["straight_run"]["length_mm"],
                                      straight_run_limit_mm=m["straight_run_limit_mm"],bow_ratio=m["bow"]["bow_ratio"])
            changes.append(dict(family="area_node",node=node,neighbours=indices,shares=shares.tolist()))
    if contacts is not None and cost(shares):
        from joint_select import apply_move
        curves,origin = contacts
        fine = True
        # Only slide within a single CAD span. Both adjacent wall intervals
        # must be regenerated from the very same source parameter.
        for fraction in (.36,.18,.08):
            for node,indices in arms.items():
                if not cost(shares):
                    break
                wall = [i for i in indices if output[i].get("source_interval")]
                if len(indices)!=3 or len(wall)!=2:
                    continue
                seam, = set(indices)-set(wall)
                owners = output[seam]["owners"]
                if len(owners)!=2 or {output[i]["owners"][0] for i in wall}!=set(owners):
                    continue
                ends = []
                for i in wall:
                    span,a,b = output[i]["source_interval"]
                    ends.append((span,a,b) if output[i]["nodes"][0]==node else (span,b,a))
                span,current,_ = ends[0]
                if ends[0][:2]!=ends[1][:2] or (ends[0][2]-current)*(ends[1][2]-current)>=0:
                    continue
                for _,_,end in ends:
                    trial = apply_move(output,curves,origin,node,current+fraction*(end-current),span)
                    # Similarity preserves bow and turn angles, unlike a
                    # kink at the first sample of the moved seam.
                    side = output[seam]["nodes"].index(node)
                    xy = np.asarray(output[seam]["points"])
                    z = xy[:,0]+1j*xy[:,1]
                    base = z[-1 if side==0 else 0]
                    anchor = z[0 if side==0 else -1]
                    ends_xy = trial[seam]["points"]
                    dest = complex(*ends_xy[0 if side==0 else -1])
                    shifted = base+(z-base)*((dest-base)/(anchor-base))
                    points = np.column_stack((shifted.real,shifted.imag)).tolist()
                    points[0],points[-1] = ends_xy[0],ends_xy[-1]
                    trial[seam]["points"] = points
                    trial_lines = list(lines)
                    for i in indices:
                        trial_lines[i] = LineString(trial[i]["points"])
                    if not all(_owner_is_valid(trial_lines,incident,k,limits,net) for k in owners):
                        continue
                    values = {k:measure(k,trial_lines) for k in owners}
                    updated = areas.copy()
                    updated.update(values)
                    total_new = sum(updated.values())
                    new = total_new / total_new.sum()
                    if cost(new)>=cost(shares)-1.e-6:
                        continue
                    m = seam_quality.seam_metrics(trial[seam]["points"],rules,style)
                    if not m["passed"] and (seam not in pending or
                            not set(m["failures"]).issubset(pending[seam]["failures"])):
                        continue
                    if not audit(trial_lines,unit)["ok"]:
                        continue
                    if m["passed"]:
                        pending.pop(seam,None)
                    else:
                        pending[seam] = dict(pending[seam],start_mm=trial[seam]["points"][0],
                            failures=m["failures"],straight_run_mm=m["straight_run"]["length_mm"],
                            straight_run_limit_mm=m["straight_run_limit_mm"],bow_ratio=m["bow"]["bow_ratio"])
                    output,lines,areas,shares = trial,trial_lines,updated,new
                    changes.append(dict(family="area_contact",node=node,edge=seam,span=span,to=current+fraction*(end-current),shares=new.tolist()))
                    break
    unresolved[:] = list(pending.values())
    return output,changes
