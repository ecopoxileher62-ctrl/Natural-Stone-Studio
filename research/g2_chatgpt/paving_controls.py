"""Per-region controls shared by the desktop and the planar worker."""
import math
import random

SCALES = {"small": .92, "standard": 1., "large": 1.05}
AREA_TARGETS = {"reference": None, "more_large": (.37, .50, .13),
                "balanced": (.35, .50, .15), "more_small": (.33, .50, .17)}


def controls(config):
    size = config.get("stone_scale", "standard")
    ratio = config.get("area_mix", "reference")
    spread = config.get("placement", "reference")
    if size not in SCALES or ratio not in AREA_TARGETS or spread not in ("reference", "mixed"):
        raise ValueError("石材尺度或大小板设置无效")
    low = config.get("joint_mm", 0)
    high = config.get("joint_max_mm", low)
    if not all(type(v) in (int, float) and math.isfinite(v) and 0 <= v <= 100 for v in (low, high)):
        raise ValueError("缝宽须在 0 到 100 mm 之间")
    mode = config.get("joint_mode", "tight" if low == 0 else "equal")
    if not ((mode == "tight" and low == high == 0)
            or (mode == "equal" and 0 < low == high)
            or (mode == "variable" and 0 < low < high)):
        raise ValueError("等宽缝须大于零，不等宽缝须满足 0 < 最小缝宽 < 最大缝宽")
    fidelity = config.get("fidelity", "balanced")
    if fidelity not in ("close", "balanced", "free"):
        raise ValueError("风格保持程度无效")
    extra = {} if fidelity == "balanced" else {"fidelity": fidelity}
    if config.get("custom_sha"):
        extra["custom_sha"] = config["custom_sha"]
    return dict(**extra, stone_scale=size, area_mix=ratio, placement=spread,
                joint_mode=mode, joint_mm=low, joint_max_mm=high)


def apply_design(plan, options, area):
    # Reserve the fitted reference peak. Scale only the rest of the field.
    factor = SCALES[options["stone_scale"]]
    if factor != 1:
        free = max(0., area - plan["peak_area_mm2"])
        count = plan["piece_count"] + round(free / plan["unit_mm"]**2 * (factor**-2 - 1))
        plan["piece_count"] = max(3, count)
    mix = AREA_TARGETS[options["area_mix"]]
    if mix:
        plan["target_area_share"] = dict(zip("PMS", mix))
    plan["placement"] = options["placement"]
    plan["reserve_stock"] = factor > 1 or options["area_mix"] in ("more_large", "more_small")


def mixed_targets(target, adj):
    """Exchange upper-half targets to place large stones beside isolated small ones."""
    from reference_arc_layout import interleave_targets
    import numpy as np
    if len(target) < 10:
        return interleave_targets(target, adj, max_degree=len(target))
    neighbors = [set() for _ in target]
    for pair in adj.values():
        if len(pair) == 2:
            i, j = pair
            neighbors[i].add(j)
            neighbors[j].add(i)
    order = np.argsort(target, kind="stable")
    small = set(order[:round(.2*len(target))])
    large = set(order[-round(.2*len(target)):])
    result = target.copy()
    # Move small targets out of clusters by exchanging with nearby middle
    # targets. Only accept a strict reduction in small/small adjacencies.
    for i in order:
        if i not in small or not neighbors[i] & small:
            continue
        choices = []
        for j in neighbors[i] - small - large:
            improvement = len(neighbors[i] & small) - len(neighbors[j] & (small-{i}))
            if improvement > 0:
                choices.append((-improvement, -len(neighbors[j] & large), result[j], j))
        if choices:
            j = min(choices)[-1]
            result[i], result[j] = result[j], result[i]
            small.remove(i)
            small.add(j)
    return interleave_targets(result, adj, max_degree=len(target))


def joint_widths(request, count):
    options = controls(request)
    low, high = options["joint_mm"], options["joint_max_mm"]
    if low == high:
        return [low] * count
    rng = random.Random(f"{request['seed']}:{request['region']}")
    return [round(rng.uniform(low, high), 2) for _ in range(count)]


def joint_segments(layout):
    parts=layout.get("joint_parts",{})
    slots=layout.get("joint_slots",range(len(layout["seams"])))
    widths=layout.get("joint_widths_mm",[0.]*len(layout["seams"]))
    pool=part_pool(parts,layout["request"]) if parts else []
    for edge,k,width in zip(layout["seams"],slots,widths,strict=True):
        if str(k) not in parts:
            yield [(edge,width)]
            continue
        yield list(part_edges(edge,parts[str(k)],pool))


def part_pool(parts,request):
    keys=[k for group in parts.values() for n,k in group]
    if any(type(k)!=int or not 0<=k<1000000 for k in keys) or len(set(keys))!=len(keys):
        raise ValueError("组合缝索引无效")
    return joint_widths(request,max(keys,default=-1)+1)


def part_edges(edge,group,pool):
    pos=0
    for n,k in group:
        if type(n)!=int or n==0 or pos+abs(n)>=len(edge):
            raise ValueError("组合缝分段无效")
        yield edge[pos:pos+abs(n)+1],pool[k]
        pos+=abs(n)
    if pos!=len(edge)-1:
        raise ValueError("组合缝未完整覆盖")


def apply_joints(faces, seams, request, slots=None, runs=None, parts=None):
    """Keep the tiling for topology and subtract the shared joint network for net area."""
    from shapely import STRtree, union_all
    from shapely.geometry import LineString, Polygon
    if slots is None:
        widths = joint_widths(request, len(seams))
    else:
        if (len(slots)!=len(seams) or any(type(i)!=int or not 0<=i<1000000 for i in slots)
                or len(set(slots))!=len(slots)):
            raise ValueError("分缝宽度索引不一致")
        pool = joint_widths(request, max(slots,default=-1)+1)
        widths = [pool[i] for i in slots]
    if not any(widths):
        return {}
    # A split PL still has the original continuous offset. Separate round caps
    # at an inserted contact would change the locked net contour.
    strips_by_slot = dict(zip(slots if slots is not None else range(len(seams)),
                              zip(seams,widths,strict=True),strict=True))
    groups = []
    if parts:
        pool=part_pool(parts,request)
        for key,group in parts.items():
            slot=int(key)
            if slot not in strips_by_slot or slot not in {p[1] for p in group}:
                raise ValueError("组合缝未绑定")
            edge,_=strips_by_slot.pop(slot)
            for (path,width),(n,_) in zip(part_edges(edge,group,pool),group,strict=True):
                groups.append((path if n>0 else path[::-1],width))
    for run in runs or ():
        path = []
        for k in run:
            if k not in strips_by_slot:
                raise ValueError("连续缝索引无效")
            edge,width = strips_by_slot.pop(k)
            if path and (tuple(path[-1])!=tuple(edge[0]) or width!=last):
                raise ValueError("连续缝接点或宽度不一致")
            path.extend(edge[1:] if path else edge)
            last = width
        if not path:
            raise ValueError("空的连续缝")
        groups.append((path,last))
    strips = [LineString(edge).buffer(width/2, cap_style="round", join_style="round")
              for edge, width in [*groups,*strips_by_slot.values()]]
    tree = STRtree(strips)
    gross = net = 0.
    for face in faces:
        tile = Polygon(face["ring"])
        nearby = tree.query(tile, predicate="intersects")
        shape = tile.difference(union_all([strips[i] for i in nearby]))
        if (shape.geom_type != "Polygon" or shape.is_empty or not shape.is_valid
                or shape.interiors or shape.area <= 0):
            raise ValueError("缝宽导致板面断开或消失，请减小缝宽")
        face["net_ring"] = list(shape.exterior.coords)
        face["center"] = list(shape.representative_point().coords[0])
        gross += tile.area
        net += shape.area
    return dict(joint_widths_mm=widths, net_area_mm2=net, joint_area_mm2=gross-net)


def audit_joints(layout):
    """Rebuild the net faces from audited centerlines and the original width settings."""
    from shapely.geometry import Polygon, Point
    request = layout.get("request", {})
    widths = layout.get("joint_widths_mm")
    faces = layout["faces"]
    if widths is None and not request.get("joint_mm") and request.get("joint_mode") not in ("equal", "variable"):
        if any("net_ring" in f for f in faces):
            raise ValueError("密拼板面包含未登记的缝宽")
        return
    expected = [dict(ring=f["ring"]) for f in faces]
    computed = apply_joints(expected, layout["seams"], request, layout.get("joint_slots"),layout.get("joint_runs"),layout.get("joint_parts"))
    if not computed or widths != computed["joint_widths_mm"]:
        raise ValueError("分缝宽度与生成参数不一致")
    for key in ("net_area_mm2", "joint_area_mm2"):
        if not math.isclose(layout.get(key, -1), computed[key], abs_tol=1e-5, rel_tol=0):
            raise ValueError("接缝或净板面积不一致")
    for face, rebuilt in zip(faces, expected, strict=True):
        net = Polygon(face.get("net_ring", []))
        if (not net.is_valid or not net.contains(Point(face["center"]))
                or net.symmetric_difference(Polygon(rebuilt["net_ring"])).area > 1e-5):
            raise ValueError("净板轮廓或编号位置与分缝不一致")
