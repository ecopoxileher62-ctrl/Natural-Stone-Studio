"""Isolated editor for a single versioned planar region. Keep shared geometry atomic."""
from collections import defaultdict
from copy import deepcopy
import json
import math
from pathlib import Path
import sys

import numpy as np
from shapely import union_all
from shapely.geometry import Polygon, LineString, Point

from paving_controls import apply_joints, audit_joints


def segment(a, b):
    return tuple(sorted((tuple(a), tuple(b))))


def reshape(layout, number, mode, click, partners, locked, classify, good, rules):
    """Change the shared graph, then rebind seam diagnostics by chain identity."""
    from planar_joint import profile_arcs
    faces, seams = layout["faces"], layout["seams"]
    by_name = {f["number"]:f for f in faces}
    member = by_name[number]
    old = {number}
    incident = [i for i,pair in enumerate(partners) if number in pair and len(pair)==2]
    incident.sort(key=lambda i:LineString(seams[i]).distance(Point(click)))
    diagnostics = {}
    for d in layout.get("deviations",[]):
        start = np.asarray(d["start_mm"])+layout["origin"]
        ids = {f["number"] for f in faces if f["id"] in d["owners"]}
        matches = [l for l,pair in zip(seams,partners) if pair==ids and
                   min(math.dist(start,l[0]),math.dist(start,l[-1]))<1e-4]
        if len(matches)!=1:
            raise ValueError("无法定位原分缝记录，已保留原版。")
        diagnostics[id(matches[0])] = (matches[0],d)
    if not incident or partners[incident[0]] & locked:
        raise ValueError("所选边没有可编辑的邻板。")
    def replace(ring, line, fresh):
        path = ring[:-1]
        for chain,seq in ((line,fresh),(line[::-1],fresh[::-1])):
            if chain[0] in path:
                j = path.index(chain[0])
                shifted = path[j:]+path[:j]
                if shifted[:len(chain)]==chain:
                    return seq+shifted[len(chain):]+[seq[0]]
        raise ValueError("共享边与原轮廓不一致。")
    neighbors = {}
    if mode=="merge":
        idx = incident[0]
        old.update(partners[idx])
        merged = union_all([Polygon(by_name[n]["ring"]) for n in old])
        if merged.geom_type!="Polygon" or merged.interiors:
            raise ValueError("合并后存在孔洞或分离板。")
        ring = [list(q) for q in merged.exterior.coords]
        joins = []
        cut = seams[idx]
        for pt in (cut[0],cut[-1]):
            indices = [j for j,l in enumerate(seams) if j!=idx and pt in (l[0],l[-1])]
            if len(indices)!=2:
                continue
            i,j = indices
            third = (partners[i] & partners[j])-old
            if len(third)!=1:
                raise ValueError("无法定位邻板。")
            name, = third
            x,y = seams[i],seams[j]
            joined = (x if x[-1]==pt else x[::-1])[:-1]+(y if y[0]==pt else y[::-1])
            options = []
            if good(joined):
                options.append((joined,by_name[name]["ring"]))
            if name not in locked:
                for arc in profile_arcs(joined,rules,skews=(0.,)):
                    fresh = arc["points"].tolist()
                    if good(fresh):
                        adjusted = replace(by_name[name]["ring"],joined,fresh)
                        if classify(adjusted)==by_name[name]["grade"]:
                            options.append((fresh,adjusted))
            joins.append((i,j,name,joined,options))
        from itertools import product
        for combo in product(*(entry[-1] for entry in joins)):
            trial = ring
            for (_,_,_,joined,_),(fresh,_) in zip(joins,combo):
                trial = replace(trial,joined,fresh)
            if classify(trial):
                break
        else:
            raise ValueError("合并后超出邻板、板形或荒料限制。")
        removed = {idx}
        for (i,j,name,joined,_),(fresh,adjusted) in zip(joins,combo):
            seams[i] = fresh
            removed.add(j)
            if fresh!=joined:
                neighbors[name] = adjusted
                by_name[name]["ring"] = adjusted
        seams[:] = [l for k,l in enumerate(seams) if k not in removed]
        rings = [trial]
    else:
        from junctions import SHORT, audit
        minimum = SHORT*math.sqrt(layout["request"]["area"]/len(faces))
        shared = {segment(a,b) for line in seams for a,b in zip(line,line[1:])}
        wall = [[a,b] for a,b in zip(member["ring"],member["ring"][1:])
                if segment(a,b) not in shared and math.dist(a,b)>2*minimum]
        for line in wall:
            incident.append(len(seams))
            seams.append(line)
            partners.append({number})
        def contacts(i):
            line = seams[i]
            if partners[i] & locked or LineString(line).length<=2*minimum:
                return
            neighbor = next(iter(partners[i]-{number}),None)
            for t in (.5,.40,.60,.32,.68):
                pt = list(LineString(line).interpolate(t,normalized=True).coords[0])
                if min(math.dist(pt,e) for e in (line[0],line[-1]))<=minimum:
                    continue
                if neighbor is None:
                    if LineString(line).covers(Point(pt)):
                        yield i,None,None,[line[0],pt],[pt,line[-1]]
                    continue
                j = min(range(len(line)),key=lambda j:math.dist(pt,line[j]))
                if j>1 and j<len(line)-2 and good(line[:j+1]) and good(line[j:]):
                    yield i,neighbor,by_name[neighbor]["ring"],line[:j+1],line[j:]
                for first,second in zip(profile_arcs([line[0],pt],rules,skews=(0.,)),
                                        profile_arcs([pt,line[-1]],rules,skews=(0.,))):
                    x,y = first["points"].tolist(),second["points"].tolist()
                    if not good(x) or not good(y):
                        continue
                    ring = replace(by_name[neighbor]["ring"],line,x[:-1]+y)
                    if classify(ring)==by_name[neighbor]["grade"]:
                        yield i,neighbor,ring,x,y
                        break

        def cuts():
            choices = [list(contacts(i)) for i in reversed(incident)]
            for pos,group in enumerate(choices):
                for i,n,r,x,y in group:
                    base = replace(member["ring"],seams[i],x[:-1]+y)
                    for j,m,h,z,w in (item for group2 in choices[pos+1:] for item in group2):
                        if n is not None and n==m:
                            continue
                        path = replace(base,seams[j],z[:-1]+w)[:-1]
                        a,b = sorted((path.index(y[0]),path.index(w[0])))
                        if math.dist(path[a],path[b])<=minimum:
                            continue
                        for arc in profile_arcs([path[a],path[b]],rules):
                            line = arc["points"].tolist()
                            if not good(line):
                                continue
                            pair = [path[a:b]+line[::-1],path[b:]+path[:a]+line]
                            if all(classify(q) for q in pair):
                                trial = [s for k,s in enumerate(seams) if k not in (i,j)]
                                trial.extend([x,y,z,w,line])
                                if not audit([LineString(s) for s in trial],minimum/SHORT)["ok"]:
                                    continue
                                yield i,j,x,y,z,w,line,pair,{k:v for k,v in ((n,r),(m,h)) if k}
        result = next(cuts(),None)
        if result is None:
            raise ValueError("此板无法安全拆分，请选择更大的板。")
        i,j,x,y,z,w,line,rings,neighbors = result
        for name,ring in neighbors.items():
            by_name[name]["ring"] = ring
        if wall:
            del seams[-len(wall):]
        for idx,first,second in ((i,x,y),(j,z,w)):
            if len(partners[idx])==2:
                seams[idx] = first
                seams.append(second)
        seams.append(line)

    edges = {segment(a,b) for line in seams for a,b in zip(line,line[1:])}
    next_id = max(f["id"] for f in faces)+1
    faces[:] = [f for f in faces if f["number"] not in old]
    for idx,ring in enumerate(rings):
        grade = classify(ring)
        wall = any(segment(a,b) not in edges for a,b in zip(ring,ring[1:]))
        uid = next_id if idx else member["id"]
        name = f"R{layout['request']['region']}-{grade}{'w' if wall else ''}{uid+1:02d}"
        faces.append(dict(id=uid,number=name,grade=grade,ring=ring))
        old.add(name)
    lookup = defaultdict(set)
    for f in faces:
        for a,b in zip(f["ring"],f["ring"][1:]):
            lookup[segment(a,b)].add(f["id"])
    layout["deviations"] = []
    for i,line in enumerate(seams):
        pair = lookup[segment(*line[:2])]
        if len(pair)!=2 or any(lookup[segment(a,b)]!=pair for a,b in zip(line,line[1:])):
            raise ValueError("共享边所属板不一致。")
        if id(line) in diagnostics:
            _,d = diagnostics[id(line)]
            d.update(edge=i,owners=sorted(pair))
            layout["deviations"].append(d)
    return old | set(neighbors)


def edit(source, number, mode, amount, click):
    from stone_limit_worker import LIVE, stone_scale_factor
    sys.path.insert(0, str(LIVE))
    import curve_trial  # bootstrap the frozen geometry modules
    import regions
    import planar_speed
    from grade_bands import evaluate_area_share, large_band_upper_mm
    from shared_seam_runtime import thresholds, seam_quality
    from stock_scale import audit_scale
    from stone_limit_generation import polygon_metrics

    layout = deepcopy(source)
    audit_joints(layout)
    faces, seams = layout["faces"], layout["seams"]
    req = layout["request"]
    style = req["style"]
    scale = layout.get("scale")
    if not scale or not layout.get("grade_distribution", {}).get("passed"):
        raise ValueError("此区缺少合格的面积分级，暂不能改形。")
    if mode not in ("size", "bend", "shape", "free", "regenerate", "split", "merge") or not 0 < abs(amount) <= 50:
        raise ValueError("调整量应在 ±50 mm 以内且不能为零。")
    locked = set(layout.get("locked_stones", []))
    if number in locked and mode!="regenerate":
        raise ValueError("请先解锁所选石板。")
    if number not in {f["number"] for f in faces}:
        raise ValueError("未找到选中的石板。")
    polygons = {f["number"]: Polygon(f["ring"]) for f in faces}
    owners = defaultdict(set)
    pinned = set()
    for f in faces:
        ring = f["ring"]
        if f["number"] in locked:
            pinned.update(map(tuple, ring))
        for a,b in zip(ring,ring[1:]):
            owners[segment(a,b)].add(f["number"])
    for key, group in owners.items():
        if len(group)==1:
            pinned.update(key)
    partners = [owners[segment(s[0],s[1])] for s in seams]
    adjacent = [i for i,pair in enumerate(partners) if number in pair]
    if not adjacent:
        raise ValueError("没有可调整的共享边。")
    if mode in ("bend","free"):
        adjacent = [min(adjacent,key=lambda i:LineString(seams[i]).distance(Point(click)))]
    net = tuple(sorted(req["size"], reverse=True))
    if tuple(scale["stock_mm"]) != net:
        raise ValueError("此项目的荒料参数不一致。")
    planar_speed.set_largest_board(style,scale["reference_long_mm"],large_band_upper_mm(*net))
    unit = math.sqrt(req["area"]/len(faces))
    factor = stone_scale_factor(style,unit)
    planar_speed.set_scale_factor(factor)
    rules = thresholds(style, factor)
    limits = dict(maximum_length_mm=net[0],maximum_width_mm=net[1])

    def classify(ring):
        poly = Polygon(ring)
        if not poly.is_valid or not poly.area or poly.interiors:
            return None
        from ring_edges import count
        if not 5<=count(poly)<=8:
            return None
        state = regions.stone([LineString(ring)])
        check = polygon_metrics(poly,state["measure"],limits,net,regions.exact_stock_fit)
        if state["hard"] or check["violations"]:
            return None
        return getattr(state["grade"],"value",None)

    def good(line):
        return seam_quality.seam_metrics(line,rules,style)["passed"]

    by_name = {f["number"]:f for f in faces}
    affected = set()
    if mode=="regenerate":
        from planar_joint import profile_arcs
        import random
        if not locked or not locked.issubset(by_name):
            raise ValueError("请先锁定需要保留的板。")
        rng = random.Random(f"{req['seed']}/{len(layout.get('manual_edits',[]))}")
        order = list(range(len(seams)))
        rng.shuffle(order)
        for i in order:
            pair, line = partners[i], seams[i]
            if len(pair)!=2 or pair & locked or not good(line):
                continue
            if any(tuple(q) in pinned for q in line[1:-1]):
                continue
            # Both rings must contain the entire chain, possibly across index zero.
            paths = {}
            for name in pair:
                ring = by_name[name]["ring"][:-1]
                for reverse in (False,True):
                    chain = line[::-1] if reverse else line
                    if chain[0] not in ring:
                        continue
                    j = ring.index(chain[0])
                    path = ring[j:]+ring[:j]
                    if path[:len(line)]==chain:
                        paths[name] = (reverse,path[len(line):])
                        break
            if len(paths)!=2:
                continue
            for arc in profile_arcs(line,rules,skews=(rng.uniform(-.55,.55),)):
                points = arc["points"].tolist()
                if points==line or not good(points):
                    continue
                trial = {}
                for name,(rev,tail) in paths.items():
                    seq = points[::-1] if rev else points
                    ring = seq+tail+[seq[0]]
                    if classify(ring)!=by_name[name]["grade"]:
                        break
                    trial[name] = ring
                if len(trial)==2:
                    for name,ring in trial.items():
                        by_name[name]["ring"] = ring
                    seams[i] = points
                    affected.update(pair)
                    break
    elif mode in ("split","merge"):
        affected = reshape(layout,number,mode,click,partners,locked,classify,good,rules)
    else:
        center = np.array(polygons[number].centroid.coords[0])
        mapping = {}
        affected = set()
        for i in adjacent:
            pair = partners[i]
            if len(pair)!=2 or pair & locked:
                if mode in ("bend","free"):
                    raise ValueError("共享边另一侧已锁定。")
                continue
            points = np.asarray(seams[i],float)
            if len(points)<3 or not seam_quality.seam_metrics(seams[i],rules,style)["passed"]:
                if mode in ("bend","free"):
                    raise ValueError("此处为直线或存在原始偏差，请选择合格弧线。")
                continue
            chord = points[-1]-points[0]
            normal = np.array([-chord[1],chord[0]])/np.linalg.norm(chord)
            if normal @ (center-points[0]) > 0:
                normal = -normal
            t = np.cumsum(np.r_[0.,np.linalg.norm(np.diff(points,axis=0),axis=1)])
            t /= t[-1]
            weight = np.sin(np.pi*t)
            if mode=="free":
                idx = 1 + np.argmin(np.linalg.norm(points[1:-1]-click,axis=1))
                radius = min(.36,t[idx],1-t[idx])
                weight = np.cos(np.pi*.5*np.minimum(1.,abs(t-t[idx])/radius))**2
            if mode=="shape":
                weight *= (1-2*t)*2.5
            moved = (points + amount*weight[:,None]*normal).tolist()
            moved[0],moved[-1] = seams[i][0],seams[i][-1]
            if any(tuple(q) in pinned for q in seams[i][1:-1]):
                raise ValueError("不能移动外轮廓或锁定板。")
            if not seam_quality.seam_metrics(moved,rules,style)["passed"]:
                if mode in ("bend","free"):
                    raise ValueError("此调整不符合当前风格的弧线要求，请减小幅度或换边。")
                continue
            for old,new in zip(seams[i][1:-1],moved[1:-1]):
                mapping[tuple(old)] = new
            affected.update(pair)
            seams[i] = moved
        for name in affected:
            f = by_name[name]
            f["ring"] = [mapping.get(tuple(q),q) for q in f["ring"]]
    if not affected:
        raise ValueError("没有可安全调整的共享弧线，已保留原版。")
    updated = {}
    for f in faces:
        key = f["number"]
        if key not in affected:
            continue
        poly = Polygon(f["ring"])
        if classify(f["ring"])!=f["grade"]:
            raise ValueError(f"{key} 超出板形、分级或荒料限制，请减小幅度。")
        updated[key] = poly
        f["center"] = list(poly.representative_point().coords[0])
    if mode=="size" and amount*(updated[number].area-polygons[number].area)<=0:
        raise ValueError("无法按所选方向调整大小。")
    prior = union_all([polygons[k] for k in affected if k in polygons])
    now = union_all(list(updated.values()))
    if prior.symmetric_difference(now).area>1e-5 or abs(sum(f.area for f in updated.values())-now.area)>1e-5:
        raise ValueError("修改后存在重叠或空隙。")
    boundary = defaultdict(int)
    for f in faces:
        for a,b in zip(f["ring"],f["ring"][1:]):
            boundary[segment(a,b)] += 1
    walls = [LineString(k) for k,v in boundary.items() if v==1]
    if not regions.audit([LineString(s) for s in seams]+walls,unit)["ok"]:
        raise ValueError("节点过近或分缝交叉，已保留原版。")
    polygons.update(updated)
    shares = defaultdict(float)
    for f in faces:
        shares["Grade."+f["grade"]] += polygons[f["number"]].area/req["area"]
    grade = evaluate_area_share(shares,style,target=scale.get("target_area_share"))
    if not grade["passed"]:
        raise ValueError("修改后大小板面积比例超限。")
    grade["count_share"] = {g:sum(f["grade"]==g for f in faces)/len(faces) for g in "PMS"}
    layout["grade_distribution"].update(grade)
    layout["scale"] = audit_scale(scale,faces)
    for k in ("joint_widths_mm","net_area_mm2","joint_area_mm2"):
        layout.pop(k,None)
    for f in faces:
        f.pop("net_ring",None)
    layout.update(apply_joints(faces,seams,req))
    audit_joints(layout)
    final = {f["number"]:f for f in faces}
    for old in source["faces"]:
        new = final.get(old["number"])
        if old["number"] in locked and new!=old:
            raise ValueError("修改影响锁定板，已保留原版。")
    layout["production_released"] = False
    layout.setdefault("manual_edits",[]).append(dict(number=number,mode=mode,mm=amount if mode in ("free","size","shape","bend") else None,affected=sorted(affected)))
    return layout


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    try:
        data = edit(**json.loads((folder/"edit.json").read_bytes()))
    except ValueError as exc:
        (folder/"error.txt").write_text(str(exc),encoding="utf8")
        raise
    (folder/"result.json").write_text(json.dumps(data),encoding="utf8")
