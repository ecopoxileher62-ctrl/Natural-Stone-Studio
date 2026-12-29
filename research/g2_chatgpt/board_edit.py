"""Isolated editor for a single versioned planar region. No generation or scoring."""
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
    if mode not in ("size", "bend", "shape") or not 0 < abs(amount) <= 50:
        raise ValueError("调整量应在 ±50 mm 以内且不能为零。")
    locked = set(layout.get("locked_stones", []))
    if number in locked:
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
    if mode=="bend":
        adjacent = [min(adjacent,key=lambda i:LineString(seams[i]).distance(Point(click)))]
    net = tuple(sorted(req["size"], reverse=True))
    if tuple(scale["stock_mm"]) != net:
        raise ValueError("此项目的荒料参数不一致。")
    planar_speed.set_largest_board(style,scale["reference_long_mm"],large_band_upper_mm(*net))
    unit = math.sqrt(req["area"]/len(faces))
    factor = stone_scale_factor(style,unit)
    planar_speed.set_scale_factor(factor)
    rules = thresholds(style, factor)
    center = np.array(polygons[number].centroid.coords[0])
    mapping = {}
    affected = set()
    for i in adjacent:
        pair = partners[i]
        if len(pair)!=2 or pair & locked:
            if mode=="bend":
                raise ValueError("共享边另一侧已锁定。")
            continue
        points = np.asarray(seams[i],float)
        if len(points)<3 or not seam_quality.seam_metrics(seams[i],rules,style)["passed"]:
            if mode=="bend":
                raise ValueError("此处为直线或存在原始偏差，请选择合格弧线。")
            continue
        chord = points[-1]-points[0]
        normal = np.array([-chord[1],chord[0]])/np.linalg.norm(chord)
        if normal @ (center-points[0]) > 0:
            normal = -normal
        t = np.cumsum(np.r_[0.,np.linalg.norm(np.diff(points,axis=0),axis=1)])
        t /= t[-1]
        weight = np.sin(np.pi*t)
        if mode=="shape":
            weight *= (1-2*t)*2.5
        moved = (points + amount*weight[:,None]*normal).tolist()
        moved[0],moved[-1] = seams[i][0],seams[i][-1]
        if any(tuple(q) in pinned for q in seams[i][1:-1]):
            raise ValueError("不能移动外轮廓或锁定板。")
        if not seam_quality.seam_metrics(moved,rules,style)["passed"]:
            if mode=="bend":
                raise ValueError("此调整不符合当前风格的弧线要求，请减小幅度或换边。")
            continue
        for old,new in zip(seams[i][1:-1],moved[1:-1]):
            mapping[tuple(old)] = new
        affected.update(pair)
        seams[i] = moved
    if not mapping:
        raise ValueError("没有可安全移动的弧线，请换板或减小幅度。")
    limits = dict(maximum_length_mm=net[0],maximum_width_mm=net[1])
    updated = {}
    for f in faces:
        key = f["number"]
        if key not in affected:
            continue
        f["ring"] = [mapping.get(tuple(q),q) for q in f["ring"]]
        poly = Polygon(f["ring"])
        if not poly.is_valid or not poly.area:
            raise ValueError("调整后轮廓相交，已保留原版。")
        state = regions.stone([LineString(f["ring"])])
        check = polygon_metrics(poly,state["measure"],limits,net,regions.exact_stock_fit)
        if state["hard"] or check["violations"] or getattr(state["grade"],"value",None)!=f["grade"]:
            raise ValueError(f"{key} 超出板形、分级或荒料限制，请减小幅度。")
        updated[key] = poly
        f["center"] = list(poly.representative_point().coords[0])
    if mode=="size" and amount*(updated[number].area-polygons[number].area)<=0:
        raise ValueError("无法按所选方向调整大小。")
    prior = union_all([polygons[k] for k in affected])
    now = union_all(list(updated.values()))
    if prior.symmetric_difference(now).area>1e-5 or abs(sum(f.area for f in updated.values())-now.area)>1e-5:
        raise ValueError("修改后存在重叠或空隙。")
    if not regions.audit([LineString(s) for s in seams]+[LineString(k) for k,v in owners.items() if len(v)==1],unit)["ok"]:
        raise ValueError("节点过近或分缝交叉，已保留原版。")
    polygons.update(updated)
    shares = defaultdict(float)
    for f in faces:
        shares["Grade."+f["grade"]] += polygons[f["number"]].area/req["area"]
    grade = evaluate_area_share(shares,style,target=scale.get("target_area_share"))
    if not grade["passed"]:
        raise ValueError("修改后大小板面积比例超限。")
    layout["grade_distribution"].update(grade)
    layout["scale"] = audit_scale(scale,faces)
    for k in ("joint_widths_mm","net_area_mm2","joint_area_mm2"):
        layout.pop(k,None)
    for f in faces:
        f.pop("net_ring",None)
    layout.update(apply_joints(faces,seams,req))
    audit_joints(layout)
    for old,new in zip(source["faces"],faces):
        if old["number"] in locked and new!=old:
            raise ValueError("修改影响锁定板，已保留原版。")
    layout["production_released"] = False
    layout.setdefault("manual_edits",[]).append(dict(number=number,mode=mode,mm=amount,affected=sorted(affected)))
    return layout


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    try:
        data = edit(**json.loads((folder/"edit.json").read_bytes()))
    except ValueError as exc:
        (folder/"error.txt").write_text(str(exc),encoding="utf8")
        raise
    (folder/"result.json").write_text(json.dumps(data),encoding="utf8")
