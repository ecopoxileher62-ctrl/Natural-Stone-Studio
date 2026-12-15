"""Split a stone that owns too many edges into two compliant stones.

A stone with nine real neighbours cannot be repaired by choosing another
seam shape: the extra edges are real. Such a stone is also a large stone,
and a large stone has room for two. This module cuts the stone along a
straight line and rebuilds the edge list so that the two halves are two
stones.

The cut is performed on the shaped edges, where every edge carries its
final curve. The two points where the cut meets the stone boundary fall
on two boundary edges; those edges are split at the cut point, and the cut
itself becomes the seam between the two halves. The new seam therefore
shares its endpoints with the neighbouring stones exactly, so the
construction DXF keeps writing every shared seam once.

The half an edge belongs to is decided by the geometry, not by a hand
derived rule: after the cut the whole layout is polygonised and every
edge is assigned to the face that lies on its side.

The cut is only kept when both halves pass the full gate set on their
own: five to eight effective edges, a width at or above the grade floor,
a fitting stock block and a valid grade. Otherwise the stone is left
untouched and the failure stays visible.
"""
from __future__ import annotations

import time
from collections import defaultdict

import numpy as np

# The gate set a stone has to pass.
MIN_EDGES = 5
MAX_EDGES = 8
MIN_WIDTH_MM = 200.0
STOCK = (1170.0, 570.0)


def measure(face):
    """Grade a candidate face: edges, width, aspect, stock and validity."""
    from field_sample import GRADER, exact_stock_fit
    from ring_edges import count
    graded = GRADER.classify("x", face)
    m = graded.measure
    fit = exact_stock_fit(list(face.exterior.coords)[:-1], *STOCK, tolerance=0)
    return {
        "edges": max(count(face), m.effective_edge_count),
        "width": round(m.effective_width_mm, 2),
        "aspect": round(m.aspect_ratio, 3),
        "stock": bool(fit.fits),
        "valid": bool(graded.valid),
    }


def acceptable(report):
    return (MIN_EDGES <= report["edges"] <= MAX_EDGES
            and report["width"] >= MIN_WIDTH_MM
            and report["stock"] and report["valid"])


def face_of(edges, stone):
    """Rebuild one stone face from the edges it owns."""
    from shapely.geometry import LineString
    from shapely.ops import polygonize_full
    own = [LineString(e["points"]) for e in edges if stone in e["owners"]]
    polys, _, _, _ = polygonize_full(own)
    if len(polys.geoms) != 1:
        return None
    return polys.geoms[0]


def _split_edge_at(edges, index, position, node_id):
    """Split one edge at a point and return the new node id.

    The edge keeps the part up to the cut and a second edge carries the
    rest. Both parts end exactly on the cut point, so the neighbours stay
    connected without a gap.
    """
    from shapely.geometry import LineString, Point
    e = edges[index]
    points = [np.asarray(p, dtype=float) for p in e["points"]]
    line = LineString(points)
    cut = np.asarray(position, dtype=float)
    travelled = line.project(Point(cut))
    total = line.length
    if total <= 0 or travelled <= 1e-6 or travelled >= total - 1e-6:
        return None
    # The part of the polyline before the cut and the part after it.
    head = []
    tail = []
    acc = 0.0
    for a, b in zip(points, points[1:]):
        seg = float(np.linalg.norm(b - a))
        end = acc + seg
        if end < travelled:
            head.append(a)
        elif end > travelled:
            # The cut lies inside this segment: the tail starts at its
            # far end, the head already holds the points before it.
            tail.append(b)
        else:
            head.append(a)
            tail.append(b)
            break
        acc = end
    if not head:
        head = [points[0]]
    if not tail:
        return None
    head = head + [cut]
    tail = [cut] + tail
    owners = list(e["owners"])
    original_second = e["nodes"][1]
    e["nodes"] = [e["nodes"][0], node_id]
    e["points"] = [p.tolist() for p in head]
    edges.append(dict(nodes=[node_id, original_second], owners=owners,
                      points=[p.tolist() for p in tail]))
    return node_id


def _cut_points(face, cutter):
    """The two points where the cut meets the stone boundary."""
    hits = face.exterior.intersection(cutter)
    if hits.geom_type == "Point":
        return [hits]
    if hits.geom_type == "MultiPoint":
        return list(hits.geoms)
    return []


def _assign_by_geometry(edges, stone, new_stone, halves):
    """Give every edge of the split stone to the half it lies on.

    The decision is geometric. After the cut the stone is two polygons,
    and every piece of its former boundary lies on the boundary of one of
    them. A piece that lies on the first half keeps the original stone, a
    piece on the second half goes to the new stone. The neighbour on the
    other side of a shared seam keeps that seam in full, so the layout
    around the cut stays closed.
    """
    from shapely.geometry import LineString
    boundaries = [h.boundary for h in halves]
    for e in edges:
        if stone not in e["owners"] and new_stone not in e["owners"]:
            continue
        line = LineString(e["points"])
        if line.is_empty:
            continue
        probe = line.interpolate(0.5, normalized=True)
        side = None
        for index, boundary in enumerate(boundaries):
            if boundary.distance(probe) < 1e-6:
                side = index
                break
        if side is None:
            continue
        target = stone if side == 0 else new_stone
        e["owners"] = [target if o in (stone, new_stone) else o
                       for o in e["owners"]]
    return edges


def _junction_points(edges, unit):
    """The points where exactly three edges meet, and their spacing rule.

    The cut turns the cut point into a three way junction, so it has to
    stay clear of the junctions that are already there. The clearance is
    the one the junction audit uses.
    """
    from collections import defaultdict
    from shapely.geometry import LineString
    arms = defaultdict(list)
    for e in edges:
        xy = np.asarray(e["points"], dtype=float)
        for end in (0, -1):
            pt = tuple(xy[end])
            vec = xy[-1 - end] - xy[end]
            norm = np.linalg.norm(vec)
            arms[pt].append(vec / norm if norm else vec)
    return [p for p, v in arms.items() if len(v) == 3], arms


def _clear_of_junctions(point, junctions, unit):
    """Whether a cut point keeps away from the existing junctions."""
    if not junctions:
        return True
    from scipy.spatial import cKDTree
    tree = cKDTree(junctions)
    distance = float(tree.query(np.asarray(point))[0]) / unit
    return distance > 0.34


def _try_splits(edges, face, stone, new_stone, next_id, start, budget, unit):
    """Sweep a cut across the stone and keep the first compliant result."""
    from shapely.geometry import LineString
    from shapely.ops import split
    minx, miny, maxx, maxy = face.bounds
    width = maxx - minx
    height = maxy - miny
    along = "x" if width >= height else "y"
    span = max(width, height)
    junctions, _ = _junction_points(edges, unit)
    # The clearance of a cut point from the nearest junction varies over
    # a narrow window, so the sweep is coarse first and then refined
    # around the positions that satisfy the gate set.
    coarse = np.linspace(0.3, 0.7, 81)
    fine = []
    for frac in coarse:
        fine.append(frac)
        fine.append(frac)
    fractions = sorted(set(list(coarse) + list(np.linspace(0.30, 0.70, 401))))
    for frac in fractions:
        if time.monotonic() - start > budget:
            return None
        if along == "x":
            cut = minx + span * frac
            cutter = LineString([(cut, miny - 200.0), (cut, maxy + 200.0)])
        else:
            cut = miny + span * frac
            cutter = LineString([(minx - 200.0, cut), (maxx + 200.0, cut)])
        try:
            parts = split(face, cutter)
        except Exception:
            continue
        if len(parts.geoms) != 2:
            continue
        halves = sorted(parts.geoms, key=lambda p: -p.area)
        left, right = measure(halves[0]), measure(halves[1])
        if not (acceptable(left) and acceptable(right)):
            continue
        points = _cut_points(face, cutter)
        if len(points) != 2:
            continue
        # The cut points become three way junctions, so they must stay
        # clear of the junctions that are already in the layout.
        if not all(_clear_of_junctions(p.coords[0], junctions, unit)
                   for p in points):
            continue
        trial = _build_split(edges, face, cutter, halves, stone, new_stone,
                             next_id)
        if trial is None:
            continue
        # The layout as a whole has to stay clean: a cut that introduces
        # a near junction is not an improvement.
        if not _layout_is_clean(trial, unit):
            continue
        return trial, left, right
    return None


def _layout_is_clean(edges, unit):
    """Whether the layout still passes the junction audit."""
    from junctions import audit
    from shapely.geometry import LineString
    lines = [LineString(e["points"]) for e in edges]
    report = audit(lines, unit)
    return bool(report["ok"])


def _build_split(edges, face, cutter, halves, stone, new_stone, next_id):
    """Build the edge list of the two stones."""
    from shapely.geometry import LineString
    points = _cut_points(face, cutter)
    if len(points) != 2:
        return None
    own = [j for j, e in enumerate(edges) if stone in e["owners"]]
    placements = []
    for point in points:
        best = None
        for j in own:
            d = LineString(edges[j]["points"]).distance(point)
            if best is None or d < best[0]:
                best = (d, j)
        if best is None or best[0] > 1.0:
            return None
        placements.append((point, best[1]))
    if placements[0][1] == placements[1][1]:
        return None
    working = [dict(e, owners=list(e["owners"]), points=list(e["points"]))
               for e in edges]
    nodes = []
    for point, index in placements:
        node_id = next_id
        next_id += 1
        if _split_edge_at(working, index, point.coords[0], node_id) is None:
            return None
        nodes.append(node_id)
    # The seam runs from one cut point to the other. The two points are
    # the ones the cut met the stone boundary at.
    start_point = np.asarray(placements[0][0].coords[0], dtype=float)
    end_point = np.asarray(placements[1][0].coords[0], dtype=float)
    seam = dict(nodes=[nodes[0], nodes[1]],
                owners=[stone, new_stone],
                points=[start_point.tolist(), end_point.tolist()])
    working.append(seam)
    _assign_by_geometry(working, stone, new_stone, halves)
    # The seam is the cut itself: it separates the two halves and belongs
    # to both of them, so it keeps its owners whatever the geometry says.
    seam["owners"] = [stone, new_stone]
    return working


def split_overflow_stones(edges, budget=60.0, unit=None):
    """Cut every stone that still owns more than eight edges into two."""
    start = time.monotonic()
    report = []
    # The stone numbers are the group keys the layout is read back with,
    # so a new stone takes the lowest number that is not in use yet.
    used = {o for e in edges for o in e["owners"]}
    next_id = 0
    while next_id in used:
        next_id += 1
    if unit is None:
        unit = 1.0
    for _ in range(3):
        owners = defaultdict(list)
        for j, e in enumerate(edges):
            for o in e["owners"]:
                owners[o].append(j)
        progressed = False
        for stone in sorted(owners):
            if time.monotonic() - start > budget:
                return edges, report
            face = face_of(edges, stone)
            if face is None:
                continue
            current = measure(face)
            if current["edges"] <= MAX_EDGES:
                continue
            new_stone = next_id
            result = _try_splits(edges, face, stone, new_stone, next_id,
                                 start, budget, unit)
            if result is None:
                report.append({"stone": stone, "edges": current["edges"],
                               "split": False,
                               "reason": "no cut yields two compliant stones"})
                continue
            edges, left, right = result
            next_id += 1
            while next_id in {o for e in edges for o in e["owners"]}:
                next_id += 1
            report.append({"stone": stone, "split": True,
                           "new_stone": new_stone,
                           "left": left, "right": right})
            progressed = True
            break
        if not progressed:
            break
    return edges, report
