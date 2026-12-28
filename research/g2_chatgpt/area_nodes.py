"""Fit area shares by moving interior triple nodes, never CAD contacts."""
from collections import defaultdict
import numpy as np
from shapely.geometry import LineString


def fit(edges, unresolved, style, rules, unit, net, limits, target):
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

    def measure(k):
        face = _owner_shape(tuple(lines[j] for j in incident[k]), True)[0]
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
    for step,factor in enumerate((.14,.07,.035,.015,.0075,.12,.06,.03,.015)):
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
    unresolved[:] = list(pending.values())
    return output,changes
