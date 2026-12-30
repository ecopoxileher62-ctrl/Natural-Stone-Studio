"""Shared, deterministic drag geometry for the canvas and isolated editor."""
from collections import defaultdict
from math import dist, isfinite
from shapely.geometry import LineString, Point, Polygon


def vertices(layout, selected):
    arms = defaultdict(list)
    for i, line in enumerate(layout["seams"]):
        for pt in (line[0], line[-1]):
            arms[tuple(pt)].append(i)
    owners = defaultdict(set)
    for face in layout["faces"]:
        for pt in face["ring"]:
            if tuple(pt) in arms:
                owners[tuple(pt)].add(face["number"])
    # Deviation indices may refer to the original graph, so match the
    # two face ids and the recorded endpoint rather than indexing seams.
    ids = {f["number"]:f["id"] for f in layout["faces"]}
    bad = defaultdict(list)
    for item in layout.get("deviations",[]):
        bad[frozenset(item["owners"])].append(tuple(a+b for a,b in zip(item["start_mm"],layout["origin"])))
    blocked = set()
    for i,line in enumerate(layout["seams"]):
        shared = owners[tuple(line[0])] & owners[tuple(line[-1])]
        pair = frozenset(ids[k] for k in shared)
        if any(min(dist(q,line[0]),dist(q,line[-1]))<1e-4 for q in bad.get(pair,())):
            blocked.add(i)
    allowed = set(selected) - set(layout.get("locked_stones", []))
    return {p: ids for p, ids in arms.items()
            if len(ids)==3 and len(owners[p])==3 and owners[p]<=allowed and blocked.isdisjoint(ids)}


def deform(layout, selected, mode, start, end):
    nodes = vertices(layout, selected)
    if not nodes:
        raise ValueError("请先选中同一内部三岔点周围的全部三块未锁定板。")
    if mode=="node":
        if tuple(start) not in nodes:
            raise ValueError("只能拖动高亮的内部共享节点。")
        nodes = {tuple(start): nodes[tuple(start)]}
    delta = complex(*end)-complex(*start)
    if not isfinite(abs(delta)) or not delta:
        raise ValueError("请拖动节点后松开。")
    changed = {}
    for i in sorted({k for ids in nodes.values() for k in ids}):
        line = layout["seams"][i]
        a,b = complex(*line[0]),complex(*line[-1])
        x = a+delta if tuple(line[0]) in nodes else a
        y = b+delta if tuple(line[-1]) in nodes else b
        if a==b or x==y:
            raise ValueError("分缝不能缩为一点。")
        # Similarity preserves the registered bend instead of stretching one end.
        ratio = (y-x)/(b-a)
        path = [x]+[x+(complex(*q)-a)*ratio for q in line[1:-1]]+[y]
        changed[i] = [[p.real,p.imag] for p in path]
    return changed


def cut_points(face, start, end):
    ring = Polygon(face["ring"]).exterior
    def snap(q):
        return list(ring.interpolate(ring.project(Point(q))).coords[0])
    a,b = snap(start),snap(end)
    if dist(a,b)<1e-6:
        raise ValueError("请跨过板面拖出两个不同的切口。")
    return a,b


def cut_arc(a, b, bow, skew=0.):
    """Signed maximum offset in mm relative to the user's directed stroke."""
    if not isfinite(bow) or dist(a,b)<1e-6:
        raise ValueError("拆分弧线参数无效。")
    x,y = b[0]-a[0],b[1]-a[1]
    if skew not in (-.55,0.,.55):
        raise ValueError("弧顶位置无效。")
    def height(t):
        return 4*t*(1-t)*(1+skew*(2*t-1))
    depth = bow/(dist(a,b)*max(height(i/48) for i in range(1,48)))
    result = [a]
    for i in range(1,48):
        t=i/48
        k=height(t)*depth
        result.append([a[0]+t*x-k*y,a[1]+t*y+k*x])
    return result+[b]


def apply_drag(layout, partners, pinned, good, mode, click):
    selected=set(click["selected"])
    changes=deform(layout,selected,mode,click["start"],click["end"])
    mapping={}
    affected=set()
    for i,fresh in changes.items():
        original=layout["seams"][i]
        if len(partners[i])!=2 or not partners[i]<=selected:
            raise ValueError("调整涉及未选邻板。")
        if not good(original) or not good(fresh):
            raise ValueError("涉及原有分缝偏差或新弧线未过校核，请换节点或减小位移。")
        for a,b in zip(original,fresh,strict=True):
            if a!=b:
                key=tuple(a)
                if key in pinned or mapping.setdefault(key,b)!=b:
                    raise ValueError("不能移动边界、锁定板或产生分离节点。")
        layout["seams"][i]=fresh
        affected.update(partners[i])
    for f in layout["faces"]:
        if f["number"] in affected:
            f["ring"]=[mapping.get(tuple(q),q) for q in f["ring"]]
    return affected
