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


def partition_widths(original,first,second,parts,reserved,request):
    """Map signed width intervals onto both children at their original stations."""
    from paving_controls import joint_widths
    profile=LineString(original)
    cut=profile.project(Point(first[-1]))
    pool=joint_widths(request,min(1000000,max(20000,max(reserved)+1000)))
    if not 0<cut<profile.length:
        raise ValueError("切口不能位于组合缝端点。")
    # Contacts retain the original samples or use a new validated curve.
    # Width switches are inserted explicitly before validating that curve.
    result=[[],[]]
    pos=0
    for n,k in parts:
        sign=1 if n>0 else -1
        pos+=abs(n)
        station=profile.project(Point(original[pos]))
        for side,(a,z,line) in enumerate(((0.,cut,first),(cut,profile.length,second))):
            prev=profile.project(Point(original[pos-abs(n)]))
            if station<=a+1e-8 or prev>=z-1e-8:
                continue
            key=k
            if side and prev<cut-1e-8:
                key=next((j for j,v in enumerate(pool) if v==pool[k] and j not in reserved),None)
                if key is None:
                    raise ValueError("无法保留组合缝原宽。")
                reserved.add(key)
            path=LineString(line)
            end=path.interpolate(min(1.,(station-a)/(z-a)),normalized=True)
            index=min(range(len(line)),key=lambda j:end.distance(Point(line[j])))
            if end.distance(Point(line[index]))>1e-6:
                raise ValueError("组合缝宽度切换点未保留。")
            length=index-sum(abs(v) for v,_ in result[side])
            if length<=0:
                raise ValueError("切口过于接近缝宽切换点。")
            result[side].append([sign*length,key])
    return result


def width_vertices(original,x,y,parts):
    profile=LineString(original)
    cut=profile.project(Point(x[-1]))
    pos=0
    for n,_ in parts[:-1]:
        pos+=abs(n)
        d=profile.project(Point(original[pos]))
        if abs(d-cut)<1e-8:
            continue
        line,t=(x,d/cut) if d<cut else (y,(d-cut)/(profile.length-cut))
        q=LineString(line).interpolate(t,normalized=True)
        if min(q.distance(Point(v)) for v in line)>1e-6:
            i=min(range(1,len(line)),key=lambda j:q.distance(LineString(line[j-1:j+1])))
            line.insert(i,list(q.coords[0]))


def reshape(layout, number, mode, click, partners, locked, classify, good, rules):
    """Change the shared graph, then rebind seam diagnostics by chain identity."""
    from planar_joint import profile_arcs
    faces, seams = layout["faces"], layout["seams"]
    by_name = {f["number"]:f for f in faces}
    member = by_name[number]
    slots = layout.get("joint_slots",list(range(len(seams))))
    old = {number}
    incident = [i for i,pair in enumerate(partners) if number in pair and len(pair)==2]
    manual = mode=="cut"
    if not manual and mode!="combine":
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
    if not manual and mode!="combine" and (not incident or partners[incident[0]] & locked):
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
    if mode=="combine":
        old=set(click["selected"])
        if len(old)<2 or old & locked:
            raise ValueError("请至少选择两块相邻的未锁定板。")
        merged=union_all([Polygon(by_name[n]["ring"]) for n in sorted(old)])
        if merged.geom_type!="Polygon" or merged.interiors:
            raise ValueError("所选板不连通或围住孔洞，无法合并。")
        rings=[[list(q) for q in merged.exterior.coords]]
        if not classify(rings[0]):
            raise ValueError("组合轮廓超出板形、有效边或荒料限制。")
        removed={i for i,pair in enumerate(partners) if len(pair)==2 and pair<=old}
        if not removed:
            raise ValueError("未找到可合并的共同分缝。")
        # Remove interior seams together. Retain exterior widths and original
        # adjacent faces. Join runs only when their original offsets agree.
        parts=layout.get("joint_parts",{})
        active={i:pair-old for i,pair in enumerate(partners) if i not in removed and pair&old}
        while True:
            ends=defaultdict(list)
            for i in active:
                for q in (seams[i][0],seams[i][-1]):
                    ends[tuple(q)].append(i)
            join=next(((q,i,j) for q,ids in ends.items() if len(ids)==2
                       for i,j in [ids] if active[i]==active[j]),None)
            if join is None:
                break
            q,i,j=join
            a,c=seams[i],seams[j]
            joined=(a if tuple(a[-1])==q else a[::-1])[:-1]+(c if tuple(c[0])==q else c[::-1])
            if not good(joined):
                raise ValueError("合并将改变外侧缝宽或产生不合格长缝，请调整选区。")
            run=next((r for r in layout.get("joint_runs",[]) if slots[i] in r and slots[j] in r),None)
            if run is not None:
                if abs(run.index(slots[i])-run.index(slots[j]))!=1:
                    raise ValueError("不能跨段合并连续缝。")
                if run.index(slots[i])>run.index(slots[j]):
                    joined=joined[::-1]
            elif layout.get("joint_widths_mm"):
                left=parts.pop(str(slots[i]),[[len(a)-1,slots[i]]])
                right=parts.pop(str(slots[j]),[[len(c)-1,slots[j]]])
                def reverse(group):
                    return [[-n,k] for n,k in reversed(group)]
                parts[str(slots[i])]=(left if tuple(a[-1])==q else reverse(left))+(right if tuple(c[0])==q else reverse(right))
            seams[i]=joined
            removed.add(j)
            del active[j]
        for idx in removed:
            parts.pop(str(slots[idx]),None)
        if "joint_runs" in layout:
            dropped={slots[idx] for idx in removed}
            remaining=[[k for k in r if k not in dropped] for r in layout["joint_runs"]]
            layout["joint_runs"]=[r for r in remaining if len(r)>1]
        if parts:
            layout["joint_parts"]=parts
        seams[:]=[l for k,l in enumerate(seams) if k not in removed]
        layout["joint_slots"]=[v for k,v in enumerate(slots) if k not in removed]
    elif mode=="merge":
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
                for original in layout.get("split_arcs",[]):
                    for seq in (original,original[::-1]):
                        if seq[0]==joined[0] and seq[-1]==joined[-1] and good(seq):
                            adjusted = replace(by_name[name]["ring"],joined,seq)
                            if classify(adjusted)==by_name[name]["grade"]:
                                options.append((seq,adjusted))
                for arc in profile_arcs(joined,rules):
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
        layout["joint_slots"] = [k for i,k in enumerate(slots) if i not in removed]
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
        anchors={}
        if manual:
            from selection_geometry import cut_points
            for pt in cut_points(member, click["start"], click["end"]):
                idx=min(incident, key=lambda k:LineString(seams[k]).distance(Point(pt)),default=None)
                if idx is None or LineString(seams[idx]).distance(Point(pt))>1e-6 or idx in anchors:
                    raise ValueError("请在两条不同的可拆分边上指定切口，避开短边和节点。")
                if partners[idx] & locked:
                    raise ValueError("切口涉及未选或锁定邻板，请一并选择可编辑的邻板。")
                anchors[idx]=pt
            incident=list(anchors)
        def contacts(i):
            line = seams[i]
            if partners[i] & locked or LineString(line).length<=2*minimum:
                return
            neighbor = next(iter(partners[i]-{number}),None)
            points = [anchors[i]] if manual else [
                list(LineString(line).interpolate(t,normalized=True).coords[0])
                for t in (.5,.40,.60,.32,.68)]
            for pt in points:
                if min(math.dist(pt,e) for e in (line[0],line[-1]))<=minimum:
                    continue
                if neighbor is None:
                    if LineString(line).covers(Point(pt)):
                        yield i,None,None,[line[0],pt],[pt,line[-1]]
                    continue
                j = min(range(len(line)),key=lambda j:math.dist(pt,line[j]))
                if (not manual or math.dist(pt,line[j])<1e-7) and j>1 and j<len(line)-2 and good(line[:j+1]) and good(line[j:]):
                    yield i,neighbor,by_name[neighbor]["ring"],line[:j+1],line[j:]
                for first,second in zip(profile_arcs([line[0],pt],rules,skews=(0.,)),
                                        profile_arcs([pt,line[-1]],rules,skews=(0.,))):
                    x,y = first["points"].tolist(),second["points"].tolist()
                    parts=layout.get("joint_parts",{}).get(str(slots[i]))
                    if parts:
                        width_vertices(line,x,y,parts)
                    if not good(x) or not good(y):
                        continue
                    ring = replace(by_name[neighbor]["ring"],line,x[:-1]+y)
                    if classify(ring)==by_name[neighbor]["grade"]:
                        yield i,neighbor,ring,x,y
                        break

        def options(start,end):
            if manual and click.get("bow_mm"):
                from selection_geometry import cut_arc
                reverse = math.dist(start,anchors[incident[0]])>1e-6
                if reverse:
                    yield cut_arc(end,start,click["bow_mm"],click.get("skew",0.))[::-1]
                else:
                    yield cut_arc(start,end,click["bow_mm"],click.get("skew",0.))
            else:
                for arc in profile_arcs([start,end],rules):
                    yield arc["points"].tolist()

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
                        for line in options(path[a],path[b]):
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
            if manual:
                raise ValueError("指定切口不能形成两块合格板，请移动切口或改选较大的板。")
            raise ValueError("此板无法安全拆分，请选择更大的板。")
        i,j,x,y,z,w,line,rings,neighbors = result
        for name,ring in neighbors.items():
            by_name[name]["ring"] = ring
        if wall:
            del seams[-len(wall):]
        extra=[]
        reserved=set(slots)|{k for group in layout.get("joint_parts",{}).values() for _,k in group}
        for idx,first,second in ((i,x,y),(j,z,w)):
            if len(partners[idx])==2:
                layout.setdefault("split_arcs",[]).append(seams[idx])
                seams[idx] = first
                seams.append(second)
                slot=slots[idx]
                if str(slot) in layout.get("joint_parts",{}):
                    profiles=layout["joint_parts"]
                    left,right=partition_widths(layout["split_arcs"][-1],first,second,
                                                profiles.pop(str(slot)),reserved,layout["request"])
                    slots[idx]=left[0][1]
                    extra.append(right[0][1])
                    for group in (left,right):
                        if len(group)>1 or group[0][0]<0:
                            profiles[str(group[0][1])]=group
                    continue
                if layout["request"].get("joint_mode")=="variable":
                    from paving_controls import joint_widths
                    pool=joint_widths(layout["request"],min(1000000,max(20000,max(reserved)+1000)))
                    inherited=next((k for k,v in enumerate(pool) if v==pool[slot] and k not in reserved),None)
                    if inherited is None:
                        raise ValueError("无法保留原缝宽。")
                    extra.append(inherited)
                    reserved.add(inherited)
                    runs=layout.setdefault("joint_runs",[])
                    run=next((r for r in runs if slot in r),None)
                    if run is None:
                        runs.append([slot,inherited])
                    else:
                        run.insert(run.index(slot)+1,inherited)
        seams.append(line)
        free=(k for k in range(max(slots,default=-1)+1,1000000) if k not in reserved)
        layout["joint_slots"]=slots+extra+[next(free) for _ in range(len(seams)-len(slots)-len(extra))]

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


def repartition(layout, partners, pinned, pinned_edges, classify, metric, unit):
    """Solve new triple-point coordinates across the whole unlocked mesh."""
    import random
    from junctions import SHORT, ALIGNED, audit
    req = layout["request"]
    rng = random.Random(f"mesh/{req['seed']}/{len(layout.get('manual_edits',[]))}")
    faces = {f["number"]:f for f in layout["faces"]}
    seams = layout["seams"]
    locks = set(layout["locked_stones"])
    arms = defaultdict(list)
    for i,line in enumerate(seams):
        for q in (line[0],line[-1]):
            arms[tuple(q)].append(i)
    nodes = list(arms)
    rng.shuffle(nodes)
    position = dict(zip(nodes,nodes))
    changed = set()
    origin = np.array(layout["origin"])
    reports = {}
    for d in layout.get("deviations",[]):
        start = np.array(d["start_mm"])+origin
        for i,line in enumerate(seams):
            if {faces[n]["id"] for n in partners[i]}!=set(d["owners"]):
                continue
            end = min((0,-1),key=lambda j:math.dist(start,line[j]))
            if math.dist(start,line[end])<1e-4:
                reports[i] = (d,end)
                break
        else:
            raise ValueError("分缝记录与原版不一致。")
    locked_nodes = {tuple(q) for n in locks for q in faces[n]["ring"]}
    # Keep the cap and tangent at the locked junction, not the opposite node.
    fixed = set(pinned)
    walls = defaultdict(list)
    for a,b in pinned_edges:
        walls[a].append(LineString([a,b]))
        walls[b].append(LineString([a,b]))
    for node in nodes:
        indices = arms[node]
        if node in fixed or len(indices)!=3:
            continue
        group = set.union(*(partners[i] for i in indices))
        if len(group)!=3 or group & locks:
            continue
        angle = rng.uniform(0,math.tau)
        for step in (.105,-.068,.027,-.012,.004):
            target = np.array(node)+unit*step*np.array([math.cos(angle),math.sin(angle)])
            if any(k!=node and math.dist(target,v)<=SHORT*unit for k,v in position.items()):
                continue
            mapping = {node:target.tolist()}
            candidate = {}
            for i in indices:
                line = seams[i]
                rev = tuple(line[-1])==node
                pts = np.asarray(line[::-1] if rev else line)
                # Similarity about the opposite end preserves the registered curve.
                z = pts[:,0]+1j*pts[:,1]
                z = z[-1]+(z-z[-1])*(complex(*target)-z[-1])/(z[0]-z[-1])
                fresh = np.column_stack((z.real,z.imag)).tolist()
                if req.get("joint_mm") and tuple(pts[-1]) in locked_nodes:
                    dist = np.linalg.norm(pts-pts[-1],axis=1)
                    span = max(2*req.get("joint_max_mm",req["joint_mm"]),dist[-2])
                    if dist[0]<=span:
                        break
                    t = np.clip((dist-span)/(dist[0]-span),0,1)[:,None]
                    fresh = (pts+(np.asarray(fresh)-pts)*t*t*(3-2*t)).tolist()
                fresh[0],fresh[-1] = target.tolist(),pts[-1].tolist()
                if rev:
                    fresh.reverse()
                result = metric(fresh)
                if not result["passed"] and (i not in reports or
                        not set(result["failures"]).issubset(reports[i][0]["failures"])):
                    break
                mapping.update((tuple(a),b) for a,b in zip(line[1:-1],fresh[1:-1]))
                candidate[i] = (fresh,result)
            if len(candidate)!=3:
                continue
            rings = {n:[mapping.get(tuple(q),q) for q in faces[n]["ring"]] for n in group}
            if not all(classify(ring)==faces[n]["grade"] for n,ring in rings.items()):
                continue
            moved = [node]+[next(q for q in (tuple(seams[i][0]),tuple(seams[i][-1])) if q!=position[node]) for i in indices]
            centers = [target]+moved[1:]
            nearby = [k for k,v in position.items() if k==node or any(math.dist(v,c)<=ALIGNED*unit for c in centers)]
            local = {i for k in nearby for i in arms[k]}
            lines = [LineString(candidate[i][0] if i in candidate else seams[i]) for i in local]
            if not audit(lines+[l for k in nearby for l in walls[k] if tuple(l.coords[0])==k or tuple(l.coords[0]) not in nearby],unit)["ok"]:
                continue
            for n,ring in rings.items():
                faces[n]["ring"] = ring
            for i,(fresh,m) in candidate.items():
                seams[i] = fresh
                if i in reports:
                    d,end = reports[i]
                    d.update(start_mm=(np.array(fresh[end])-origin).tolist(),
                             failures=m["failures"],straight_run_mm=m["straight_run"]["length_mm"],
                             straight_run_limit_mm=m["straight_run_limit_mm"],bow_ratio=m["bow"]["bow_ratio"])
            changed.update(group)
            position[node] = tuple(target)
            break
    layout["deviations"] = [d for d in layout.get("deviations",[]) if d["failures"]]
    layout["moved_nodes"] = sum(k!=v for k,v in position.items())
    return changed


def partition(source, number):
    """Change connectivity, then jointly rebuild the unrestricted partition.

    Each intermediate result remains private until both validation passes finish.
    """
    locked = set(source.get("locked_stones",[]))
    original = {f["number"]:Polygon(f["ring"]) for f in source["faces"]}
    if not locked or number not in original or not locked.issubset(original):
        raise ValueError("请先锁定需要保留的板。")
    available = [f for f in source["faces"] if f["number"] not in locked]
    if not available:
        raise ValueError("本区已全部锁定。")
    owners = defaultdict(list)
    for f in available:
        for a,b in zip(f["ring"],f["ring"][1:]):
            owners[segment(a,b)].append(f)

    def proposals():
        # Prefer coalescing a small pair before introducing an additional cut.
        for line in source["seams"]:
            pair = owners[segment(*line[:2])]
            if len(pair)==2 and all(f["grade"]=="S" for f in pair):
                yield "merge",pair[0]["number"],line[len(line)//2]
        for grade in ("P","M"):
            for f in available:
                if f["grade"]==grade and "w" in f["number"]:
                    yield "split",f["number"],f["center"]
            for f in available:
                if f["grade"]==grade and "w" not in f["number"]:
                    yield "split",f["number"],f["center"]

    for op,name,pt in proposals():
        try:
            base = edit(source,name,op,1,pt)
        except ValueError:
            continue
        break
    else:
        raise ValueError("当前锁定范围内没有合格的新分区，已保留原版。")
    recut = base["manual_edits"].pop()
    base.pop("split_arcs",None)
    result = edit(base,number,"mesh",1,None)
    current = {f["number"]:Polygon(f["ring"]) for f in result["faces"]}
    from shapely import STRtree
    tree = STRtree(list(current.values()))
    unchanged = [n for n,poly in original.items() if n not in locked and
                 any(poly.equals(tree.geometries[i]) for i in tree.query(poly))]
    for name in locked:
        if next(f for f in source["faces"] if f["number"]==name) not in result["faces"]:
            raise ValueError("锁定板数据发生变化，已保留原版。")
    if unchanged:
        raise ValueError(f"有 {len(unchanged)} 块未锁定板无法安全重新分区，已保留原版。")
    record = result["manual_edits"][-1]
    record.update(mode="partition",topology=recut,affected=sorted((original.keys()|current.keys())-locked))
    return result


def edit(source, number, mode, amount, click):
    if mode=="blank":
        from blank_partition import generate
        from tempfile import TemporaryDirectory
        with TemporaryDirectory(prefix="nss-blank-") as tmp:
            return generate(source,Path(tmp))
    if mode=="partition":
        return partition(source,number)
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
    if mode not in ("size", "bend", "shape", "free", "regenerate", "mesh", "split", "merge", "cut", "node", "group", "rim", "seams", "control", "combine", "rejoin","history") or not 0 < abs(amount) <= 50:
        raise ValueError("调整量应在 ±50 mm 以内且不能为零。")
    locked = set(layout.get("locked_stones", []))
    interactive = mode in ("cut","node","group","control","seams","rim","combine","rejoin","history")
    if interactive:
        selected=set(click["selected"])
        names={f["number"] for f in faces}
        if number not in selected or not selected<=names or selected & locked:
            raise ValueError("选板已失效或包含锁定板，请重新选择。")
        locked.update(names-selected)
    if number in locked and mode not in ("regenerate","mesh"):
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
    patch=layout.pop("last_cut",None)
    older=layout.pop("earlier_cuts",[])
    if mode=="history":
        target=deepcopy(click["snapshot"])
        if any(target.get(k)!=source.get(k) for k in ("request","origin","wall_spans")):
            raise ValueError("版本边界或生成参数不一致，请选择同一排板的版本。")
        audit_joints(target)
        saved={f["number"]:f for f in target["faces"]}
        if len(saved)!=len(target["faces"]) or len({f["id"] for f in saved.values()})!=len(saved):
            raise ValueError("历史版本石板编号重复。")
        missing=[n for n in locked if saved.get(n)!=by_name[n]]
        if missing:
            raise ValueError("恢复会改变未选或锁定板，请检查选区："+", ".join(sorted(missing)[:8]))
        affected={k for k in saved.keys()|by_name.keys() if saved.get(k)!=by_name.get(k)}
        if not affected:
            raise ValueError("所选版本轮廓已与当前相同。")
        # Use a complete saved topology. Never splice a stale seam into the mesh.
        target["locked_stones"]=deepcopy(source.get("locked_stones",[]))
        target["manual_edits"]=deepcopy(source.get("manual_edits",[]))
        layout=target
        faces,seams=layout["faces"],layout["seams"]
        links=defaultdict(set)
        for face in faces:
            for a,b in zip(face["ring"],face["ring"][1:]):
                links[segment(a,b)].add(face["number"])
        for line in seams:
            pair=links[segment(*line[:2])]
            if len(pair)!=2 or any(links[segment(a,b)]!=pair for a,b in zip(line,line[1:])):
                raise ValueError("历史分缝与石板不匹配。")
    elif mode=="rejoin":
        if not patch or not layout.get("manual_edits") or layout["manual_edits"][-1]["mode"] not in ("cut","rejoin","history"):
            raise ValueError("请在拆分后的版本中选择原切口及涉及的邻板。")
        changed=set(patch["changed"])
        if not changed<=selected:
            raise ValueError("请补选拆分涉及的板 "+", ".join(sorted(changed-selected)))
        original=patch["faces"]
        affected=changed|{f["number"] for f in original}
        if affected & locked or len(changed)!=len(original)+1:
            raise ValueError("原板与保留板冲突。")
        count=patch["count"]
        if len(seams)-count not in (1,2,3) or any(not pair<=changed for pair in partners[count:]):
            raise ValueError("切口拓扑已发生变化。")
        del seams[count:]
        for i,line in patch["lines"]:
            if not partners[i]<=changed or not good(line):
                raise ValueError("原分缝未通过复核。")
            seams[i]=line
        faces[:]=[f for f in faces if f["number"] not in changed]+original
        for field in ("joint_slots","joint_parts","joint_runs","deviations"):
            layout.pop(field,None)
            if field in patch:
                layout[field]=patch[field]
        links=defaultdict(set)
        for face in faces:
            for a,b in zip(face["ring"],face["ring"][1:]):
                links[segment(a,b)].add(face["number"])
        for line in seams:
            pair=links[segment(*line[:2])]
            if len(pair)!=2 or any(links[segment(a,b)]!=pair for a,b in zip(line,line[1:])):
                raise ValueError("重合后的分缝归属不一致。")
    elif mode in ("node","group","control","seams","rim"):
        from selection_geometry import apply_drag
        affected=apply_drag(layout, partners, pinned, good, mode, click)
    elif mode=="mesh":
        if not locked or not locked.issubset(by_name):
            raise ValueError("请先锁定需要保留的板。")
        affected = repartition(layout,partners,pinned,[k for k,v in owners.items() if len(v)==1],classify,
            lambda line:seam_quality.seam_metrics(line,rules,style),unit)
    elif mode=="regenerate":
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
    elif mode in ("split","merge","cut","combine"):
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
    # Use the same gross stone area as generation. The analytic DXF area
    # differs from the sampled wall polygon. Freeze the denominator before
    # applying edits so missing/extra faces still fail the completeness gate.
    gross = math.fsum(p.area for p in polygons.values())
    polygons.update(updated)
    shares = defaultdict(float)
    for f in faces:
        shares["Grade."+f["grade"]] += polygons[f["number"]].area/gross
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
    layout.update(apply_joints(faces,seams,req,layout.get("joint_slots"),layout.get("joint_runs"),layout.get("joint_parts")))
    # JSON stores points as lists. A GEOS ring may also rotate its starting vertex.
    for f in faces:
        if "net_ring" in f:
            f["net_ring"] = [list(q) for q in f["net_ring"]]
        if f["number"] in locked:
            prior_face = next(o for o in source["faces"] if o["number"]==f["number"])
            if f["ring"]!=prior_face["ring"] or ("net_ring" in f and not
                    Polygon(f["net_ring"]).equals(Polygon(prior_face["net_ring"]))):
                raise ValueError(f"{f['number']} 未选或锁定板净轮廓将改变，已保留原版。")
            f.update(deepcopy(prior_face))
    audit_joints(layout)
    final = {f["number"]:f for f in faces}
    for old in source["faces"]:
        new = final.get(old["number"])
        if old["number"] in locked and new!=old:
            raise ValueError("修改影响锁定板，已保留原版。")
    if mode=="cut":
        previous=source.get("last_cut")
        if previous:
            layout["earlier_cuts"]=older+[deepcopy(previous)]
        # Persist only the affected rings and replaced arcs, never a nested layout.
        patch={k:deepcopy(source[k]) for k in ("joint_slots","joint_parts","joint_runs","deviations") if k in source}
        patch.update(count=len(source["seams"]),changed=sorted(affected & final.keys()),
                     faces=[f for f in source["faces"] if f["number"] in affected],
                     lines=[[i,line] for i,line in enumerate(source["seams"]) if line!=seams[i]])
        layout["last_cut"]=deepcopy(patch)
    elif mode=="rejoin" and older:
        layout["last_cut"]=older.pop()
        if older:
            layout["earlier_cuts"]=older
    layout["production_released"] = False
    layout.setdefault("manual_edits",[]).append(dict(number=number,mode=mode,mm=amount if mode in ("free","size","shape","bend") else None,affected=sorted(affected)))
    if interactive:
        layout["manual_edits"][-1]["gesture"]=deepcopy({k:v for k,v in click.items() if k!="snapshot"})
    return layout


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    try:
        data = edit(**json.loads((folder/"edit.json").read_bytes()))
    except ValueError as exc:
        (folder/"error.txt").write_text(str(exc),encoding="utf8")
        raise
    (folder/"result.json").write_text(json.dumps(data),encoding="utf8")
