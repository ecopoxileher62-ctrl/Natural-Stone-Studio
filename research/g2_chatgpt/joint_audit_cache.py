"""Request-local acceleration of G0-FIVE-JUNCTIONS/junctions.audit.

Keep the full spatial query and global node test on every call. Only
immutable line measurements and exact ordered pair predicates are reused.
"""
from functools import lru_cache
from collections import defaultdict
from itertools import combinations
import numpy as np
from scipy.spatial import cKDTree
from shapely import STRtree
from shapely.geometry import LineString
from junctions import SHORT, ALIGNED, COS


def make_audit():
    @lru_cache(maxsize=8192)
    def build(raw, shape):
        return LineString(np.frombuffer(raw, dtype=np.float64).reshape(shape))

    def line(points):
        xy = np.asarray(points, dtype=np.float64)
        return build(xy.tobytes(), xy.shape)

    @lru_cache(maxsize=8192)
    def measure(item):
        xy = np.array(item.coords)
        bad = (not item.is_simple or not item.length or
               np.any(np.linalg.norm(np.diff(xy, axis=0), axis=1) == 0))
        ends = []
        for end in (0, -1):
            vec = xy[-1-end] - xy[end]
            ends.append((tuple(xy[end]), vec / max(np.linalg.norm(vec), 1.e-12)))
        return bad, ends

    @lru_cache(maxsize=32768)
    def conflict(first, second):
        if not first.intersects(second):
            return None
        hit = first.intersection(second)
        if (hit.geom_type != 'Point' or
                hit.coords[0] not in (first.coords[0], first.coords[-1]) or
                hit.coords[0] not in (second.coords[0], second.coords[-1])):
            return hit.bounds
        return None

    def audit(lines, unit):
        if unit <= 0 or not np.isfinite(unit):
            raise ValueError('bad scale')
        arms = defaultdict(list)
        bad = []
        for i, item in enumerate(lines):
            degenerate, ends = measure(item)
            if degenerate:
                bad.append(['degenerate', i])
            for pt, vec in ends:
                arms[pt].append((i, vec))
        tree = STRtree(lines)
        for i, j in tree.query(lines).T:
            if j > i:
                bounds = conflict(lines[i], lines[j])
                if bounds is not None:
                    bad.append(['cross_or_overlap', int(i), int(j), list(bounds)])
        return node_report(arms, bad, unit)

    return line, audit


def node_report(arms, bad, unit):
    nodes=[p for p,v in arms.items() if len(v)==3]
    four=[p for p,v in arms.items() if len(v)>=4]
    close=[]
    if nodes:
        for i,j in sorted(cKDTree(nodes).query_pairs(ALIGNED*unit)):
            a,b=nodes[i],nodes[j]
            length=float(np.linalg.norm(np.subtract(a,b))/unit)
            common={k for k,_ in arms[a]} & {k for k,_ in arms[b]}
            va=[v for k,v in arms[a] if k not in common]
            vb=[v for k,v in arms[b] if k not in common]
            rays=va+vb
            aligned=any(min(-float(x@y),-float(z@w))>=COS
                        for x,y,z,w in combinations(rays,4)
                        for x,y,z,w in ((x,y,z,w),(x,z,y,w),(x,w,y,z)))
            if length<=SHORT or aligned:close.append([a,b,length,aligned])
    distance=float(cKDTree(nodes).query(nodes,k=2)[0][:,1].min()/unit) if len(nodes)>1 else None
    return dict(four=four,near=close,intersections=bad,minimum_spacing=distance,
                ok=not (four or close or bad))
