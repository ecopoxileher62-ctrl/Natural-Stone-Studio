"""Generate new pieces using only the material domain and pinned constraints."""
import json
from pathlib import Path
from shapely import union_all
from shapely.geometry import Polygon, LineString


def domains(source):
    locked = set(source["locked_stones"])
    pins = [f for f in source["faces"] if f["number"] in locked]
    if not pins or len(pins)!=len(locked):
        raise ValueError("请先锁定需要保留的板。")
    covered = union_all([Polygon(f["ring"]) for f in source["faces"]])
    domain = Polygon(**source["blank_domain"]) if "blank_domain" in source else covered.simplify(0)
    if domain.symmetric_difference(covered).area>1e-5:
        raise ValueError("旧版轮廓不完整，不能重排。")
    if not domain.is_valid or abs(domain.area-source["request"]["area"])>1e-5:
        raise ValueError("区域外轮廓或孔洞与项目面积不一致。")
    rest = domain.difference(union_all([Polygon(f["ring"]) for f in pins])).simplify(0)
    if rest.is_empty:
        raise ValueError("本区已全部锁定。")
    parts = list(rest.geoms) if rest.geom_type=="MultiPolygon" else [rest]
    return domain,pins,sorted(parts,key=lambda p:p.bounds)


def prepare(source,part,folder,seed):
    import ezdxf
    folder.mkdir(parents=True,exist_ok=True)
    doc = ezdxf.new(units=4)
    for ring in (part.exterior,*part.interiors):
        doc.modelspace().add_lwpolyline(list(ring.coords)[:-1],close=True)
    doc.saveas(folder/"source.dxf")
    req = dict(source["request"],seed=seed,area=part.area)
    req.pop("boundary_min_count",None)
    (folder/"request.json").write_text(json.dumps(req),encoding="utf8")

from collections import defaultdict, Counter
from copy import deepcopy
import math
import numpy as np
from shapely.geometry import Point
from shapely.ops import polygonize_full
from paving_controls import apply_joints,audit_joints


def key(a,b):
    return tuple(sorted((tuple(a),tuple(b))))


def frame(source,pins):
    segments = {key(a,b) for f in pins for a,b in zip(f["ring"],f["ring"][1:])}
    slots = source.get("joint_slots",range(len(source["seams"])))
    return [(line,slot) for line,slot in zip(source["seams"],slots)
            if key(*line[:2]) in segments]


def assemble(source,outputs,seed):
    from stone_limit_worker import LIVE,stone_scale_factor
    import sys
    sys.path.insert(0,str(LIVE))
    import curve_trial,regions,planar_speed
    from grade_bands import evaluate_area_share,large_band_upper_mm
    from shared_seam_runtime import thresholds,seam_quality
    from stock_scale import audit_scale
    from stone_limit_generation import polygon_metrics
    from junctions import SHORT
    domain,pins,parts = domains(source)
    if len(outputs)!=len(parts):
        raise ValueError("重排缺少独立区域。")
    req=source["request"]
    style=req["style"]
    fixed=frame(source,pins)
    net=tuple(sorted(req["size"],reverse=True))
    scale=source["scale"]
    planar_speed.set_largest_board(style,scale["reference_long_mm"],large_band_upper_mm(*net))
    unit=math.sqrt(domain.area/(len(pins)+sum(len(v["faces"]) for v in outputs)))
    factor=stone_scale_factor(style,unit)
    planar_speed.set_scale_factor(factor)
    rules=thresholds(style,factor)
    limits=dict(maximum_length_mm=net[0],maximum_width_mm=net[1])
    fresh=[deepcopy(l) for v in outputs for l in v["seams"]]
    fixed_points={tuple(p) for l,_ in fixed for p in l}
    protected={tuple(pt) for line,_ in fixed for pt in (line[0],line[-1])
               if domain.boundary.distance(Point(pt))<1e-6}
    fixed_network=union_all([LineString(l) for l,_ in fixed])
    # New contacts terminate at existing lock samples. Never resample a pin.
    for l in fresh:
        for end in (0,-1):
            if Point(l[end]).distance(fixed_network)>1e-5:
                continue
            choices=[p for p in fixed_points if all(math.dist(p,t)>SHORT*unit for t in protected)]
            if not choices:
                raise ValueError("锁定轮廓缺少安全接点。")
            pt=min(choices,key=lambda p:(math.dist(l[end],p),p))
            protected.add(pt)
            arr=np.array(l if end==0 else l[::-1])
            z=arr[:,0]+1j*arr[:,1]
            moved=z[-1]+(z-z[-1])*(complex(*pt)-z[-1])/(z[0]-z[-1])
            seq=np.column_stack((moved.real,moved.imag)).tolist()
            seq[0],seq[-1]=list(pt),arr[-1].tolist()
            l[:]=seq if end==0 else seq[::-1]
    lines = [LineString(l) for l in fresh]+[LineString(l) for l,_ in fixed]
    outlines = [union_all([Polygon(f["ring"]) for f in v["faces"]]) for v in outputs]
    # Keep worker contact samples on CAD walls (projection can differ by an ulp).
    wall_lines = []
    for part,poly in zip(parts,outlines,strict=True):
        if (poly.geom_type!="Polygon" or not poly.is_valid
                or len(poly.interiors)!=len(part.interiors)
                or poly.symmetric_difference(part).area>1e-5):
            raise ValueError("重排后的独立区域与锁定边界不一致。")
        for ring in (poly.exterior,*poly.interiors):
            for a,b in zip(ring.coords,list(ring.coords)[1:]):
                edge=LineString([a,b])
                # Split long CAD walls at the ends of a separating locked tile.
                breaks=sorted((edge.project(Point(p)),p) for p in protected
                              if edge.distance(Point(p))<1e-8 and p not in (a,b))
                chain=[a]+[p for _,p in breaks]+[b]
                for x,y in zip(chain,chain[1:]):
                    side=LineString([x,y])
                    if domain.boundary.distance(side.interpolate(.5,normalized=True))<1e-7:
                        wall_lines.append(side)
    for f in pins:
        for a,b in zip(f["ring"],f["ring"][1:]):
            if domain.boundary.distance(LineString([a,b]).interpolate(.5,normalized=True))<1e-7:
                wall_lines.append(LineString([a,b]))
    network=union_all([*wall_lines,*lines])
    cells,cuts,dangles,invalid=polygonize_full(network)
    if any(not g.is_empty for g in (cuts,dangles,invalid)):
        raise ValueError("重排存在断线或未围合边，已保留原版。")
    faces=deepcopy(pins)
    ids={f["id"] for f in pins}
    unlocked=union_all(parts)
    counts=Counter()
    tiles=[]
    for cell in cells.geoms:
        if not unlocked.contains(cell.representative_point()):
            continue
        if cell.interiors or not cell.is_valid:
            raise ValueError("重排板包含孔洞。")
        state=regions.stone([LineString(cell.exterior.coords)])
        check=polygon_metrics(cell,state["measure"],limits,net,regions.exact_stock_fit)
        grade=getattr(state["grade"],"value",None)
        if state["hard"] or check["violations"] or grade not in ("P","M","S"):
            raise ValueError(f"重排板未通过板形或荒料校核 {cell.bounds} {state['measure'].effective_edge_count} {check['violations']}")
        i=len(tiles)
        while i in ids:
            i+=1
        ids.add(i)
        suffix="w" if domain.boundary.intersection(cell.boundary).length>1e-6 else ""
        faces.append(dict(id=i,number=f"R{req['region']}-{grade}{suffix}{i+1:02d}",grade=grade,
            ring=[list(p) for p in cell.exterior.coords],center=list(cell.representative_point().coords[0])))
        tiles.append(cell)
    if (len(tiles)!=sum(len(v["faces"]) for v in outputs) or
            union_all(tiles).symmetric_difference(unlocked).area>1e-5 or
            abs(sum(t.area for t in tiles)-unlocked.area)>1e-5):
        raise ValueError("重排区域覆盖不完整。")
    owners=defaultdict(set)
    shares=defaultdict(float)
    for f in faces:
        counts[f["grade"]]+=1
        shares["Grade."+f["grade"]]+=Polygon(f["ring"]).area/req["area"]
        for a,b in zip(f["ring"],f["ring"][1:]):
            owners[key(a,b)].add(f["id"])
    grade=evaluate_area_share(shares,style,target=scale.get("target_area_share"))
    if not grade["passed"]:
        raise ValueError("整区大小板面积比例超限，已保留原版。")
    grade["count_share"]={k:counts[k]/len(faces) for k in "PMS"}
    walls=[LineString(k) for k,v in owners.items() if len(v)==1]
    seams=[]
    slots=[]
    for l,slot in fixed:
        start=0
        for j in range(1,len(l)):
            if j==len(l)-1 or owners[key(l[j-1],l[j])]!=owners[key(l[j],l[j+1])]:
                seams.append(l[start:j+1])
                if slot in slots:
                    # Keep the exact inherited width on both sides of a new contact.
                    from paving_controls import joint_widths
                    pool=joint_widths(req, max(20000,max(slots)+1000))
                    reserved={v for _,v in fixed}
                    slot=next((k for k,w in enumerate(pool) if w==pool[slot] and k not in reserved and k not in slots),None)
                    if slot is None:
                        raise ValueError("无法保留锁定缝宽。")
                slots.append(slot)
                start=j
    used=set(slots)
    indices=(i for i in range(len(fresh)+len(used)) if i not in used)
    slots.extend(next(indices) for _ in fresh)
    seams.extend(fresh)
    diagnostics=[]
    for i,l in enumerate(seams):
        pair=owners[key(*l[:2])]
        if len(pair)!=2 or any(owners[key(a,b)]!=pair for a,b in zip(l,l[1:])):
            raise ValueError("锁定边与新板不共边。")
        m=seam_quality.seam_metrics(l,rules,style)
        if not m["passed"]:
            diagnostics.append(dict(edge=i,owners=sorted(pair),start_mm=(np.array(l[0])-source["origin"]).tolist(),
                failures=m["failures"],straight_run_mm=m["straight_run"]["length_mm"],
                straight_run_limit_mm=m["straight_run_limit_mm"],bow_ratio=m["bow"]["bow_ratio"],
                reason="Blank partition seam audit",trace=[],rejected={}))
    nodes=regions.audit([LineString(l) for l in seams]+walls,unit)
    if not nodes["ok"]:
        raise ValueError("新分区存在过近节点、四岔或交叉，已保留原版。")
    result=dict(request=deepcopy(req),faces=faces,seams=seams,locked_stones=list(source["locked_stones"]),
        scale=audit_scale(scale,faces),grade_distribution=grade,origin=source["origin"],
        blank_domain=dict(shell=list(domain.exterior.coords),holes=[list(r.coords) for r in domain.interiors]),
        wall_spans=source.get("wall_spans"),deviations=diagnostics,production_released=False,
        manual_edits=deepcopy(source.get("manual_edits",[])),blank_seed=seed,joint_slots=slots)
    result.update(apply_joints(faces,seams,req,slots))
    for i,f in enumerate(pins):
        if "net_ring" in f and not Polygon(f["net_ring"]).equals(Polygon(faces[i]["net_ring"])):
            raise ValueError("新接缝触及锁定板净轮廓。")
        faces[i]=deepcopy(f)
    audit_joints(result)
    result["manual_edits"].append(dict(mode="blank",number=pins[0]["number"],seed=seed,
        components=len(parts),affected=[f["number"] for f in faces[len(pins):]]))
    return result

def generate(source,folder):
    import subprocess,sys,os
    from shapely.affinity import translate
    audit_joints(source)
    domain,pins,parts=domains(source)
    seed=source.get("blank_seed",source["request"]["seed"])+1
    outputs=[]
    for i,part in enumerate(parts):
        x,y=part.bounds[:2]
        local=translate(part,-x,-y).normalize()
        job=folder/str(i)
        prepare(source,local,job,seed)
        if source["request"].get("custom_sha"):
            profile=source["scale"].get("custom_profile")
            if not profile:
                raise ValueError("此工程缺少自定义风格数据，请重新导入。")
            (job/"custom-profile.json").write_text(json.dumps(profile))
        with (job/"worker.log").open("wb") as log:
            proc=subprocess.run([sys.executable,str(Path(__file__).with_name("planar_worker.py")),str(job)],
                stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        if proc.returncode:
            raise ValueError(f"空白区域 {i+1} 未通过生成校核，原版保留。")
        v=json.loads((job/"layout.json").read_bytes())
        for line in [*v["seams"],*(f["ring"] for f in v["faces"])]:
            for pt in line:
                pt[0]+=x
                pt[1]+=y
        outputs.append(v)
    result=assemble(source,outputs,seed)
    if result["seams"]==source["seams"]:
        raise ValueError("本次生成与原版相同，未新增重复版本。")
    result["manual_edits"][-1]["effective_seeds"]=[v.get("effective_seed",seed) for v in outputs]
    return result
