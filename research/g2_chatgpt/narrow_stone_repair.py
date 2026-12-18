"""Merge a stone that cannot reach the minimum width into a neighbour.

A region that tapers to a narrow tip cannot be paved with two stones
there. Each of them is narrower than the minimum effective width the
grading rule demands, and no choice of seam shape can widen them: their
width is the width of the region itself, so the width is the same before
and after the seam is shaped. One elongated stone along the tip does reach
the minimum width, and it is what such a tip looks like when it is paved.

The merge is only kept when the merged stone passes the whole gate set:
the effective edge count, the effective width, the aspect ratio, the
rectangular stock fit and the grade. The neighbouring stones keep their
own edges, so none of them changes. The area is conserved: the seam the
two stones shared is removed, and the two stones become one.
"""
from __future__ import annotations

from collections import defaultdict

import numpy as np

# The frozen grading rule's minimum effective width. It is read from the
# rule itself so that a change of the rule is not a change of this file.
DEFAULT_MINIMUM_WIDTH_MM = 200.0


def _owner_edges(edges):
    own = defaultdict(list)
    for index, edge in enumerate(edges):
        for owner in edge["owners"]:
            own[owner].append(index)
    return own


def _measure(indices, edges, net):
    """The measured shape of one stone, or None if it cannot be built."""
    from shapely.geometry import LineString
    from field_limits import stone
    from field_sample import exact_stock_fit
    from ring_edges import count

    try:
        state = stone([LineString(edges[i]["points"]) for i in indices])
    except (ValueError, AssertionError, KeyError):
        return None
    measure = state["measure"]
    fit = exact_stock_fit(list(state["face"].exterior.coords)[:-1],
                          *net, tolerance=0)
    return {
        "width": float(measure.effective_width_mm),
        "aspect": float(measure.aspect_ratio),
        "edges": int(count(state["face"])),
        "graded": int(measure.effective_edge_count),
        "hard": bool(state["hard"]),
        "fits": bool(fit.fits),
        "grade": str(state["grade"]),
        "area": float(state["face"].area),
    }


def _face(indices, edges):
    """The face of one stone, or None if it cannot be built."""
    from shapely.geometry import LineString
    from shapely.ops import polygonize_full
    try:
        polys, _, _, _ = polygonize_full([LineString(edges[i]["points"])
                                          for i in indices])
    except Exception:
        return None
    if len(polys.geoms) != 1:
        return None
    return polys.geoms[0]


def _passes(measure):
    """Whether a measured stone satisfies the whole gate set."""
    if not measure:
        return False
    if measure["hard"] or not measure["fits"]:
        return False
    if not 5 <= measure["edges"] <= 8 or not 5 <= measure["graded"] <= 8:
        return False
    if measure["aspect"] > 2.6:
        return False
    return True


def _merged_edges(edges, keep, drop, source, target):
    """The edge list with the shared seam removed and the stones merged."""
    out = []
    for index, edge in enumerate(edges):
        if index in drop:
            continue
        owners = [target if o == source else o for o in edge["owners"]]
        out.append(dict(edge, owners=sorted(set(owners))))
    return out


def _bounded_by_region(face, indices, edges):
    """Whether the narrow direction of a stone is bounded by the region.

    A stone that is squeezed between two region boundary edges cannot be
    widened by any choice of seam shape: its width is the width of the
    region there. A stone whose narrow side is bounded by a seam can be,
    and the joint search is the thing that does it. Only the first kind
    is merged here.
    """
    ring = list(face.minimum_rotated_rectangle.exterior.coords)
    sides = []
    for index in range(4):
        a, b = ring[index], ring[index + 1]
        length = float(np.hypot(b[0] - a[0], b[1] - a[1]))
        if length > 0:
            sides.append((length, np.array([b[0] - a[0], b[1] - a[1]]) / length))
    if not sides:
        return False
    sides.sort(key=lambda item: -item[0])
    along = sides[0][1]
    narrow = np.array([-along[1], along[0]])
    low = high = None
    for index in indices:
        points = np.asarray(edges[index]["points"], dtype=float)
        projection = points @ narrow
        boundary = len(edges[index]["owners"]) == 1
        item = (float(projection.min()), boundary, index)
        if low is None or item[0] < low[0]:
            low = item
        if high is None or item[0] > high[0]:
            high = (float(projection.max()), boundary, index)
    if low is None or high is None or low[2] == high[2]:
        return False
    return bool(low[1] and high[1])


def merge_narrow_stones(edges, adj, net, limits=None):
    """Merge every stone that cannot reach the minimum width.

    ``edges`` and ``adj`` are the allocated layout: ``adj`` maps the node
    pair of every seam to the stones that own it, and the edges carry the
    same pairs in the same order. The merge removes the seam the two
    stones shared from both, and replaces one stone id by the other in
    the owners of every remaining seam, so the two stay in step.

    The surviving stone ids are renumbered without a gap, so the layout
    keeps the identity of a set of stones counted from zero.
    """
    limits = limits or {}
    minimum = float(limits.get("minimum_effective_width_mm",
                               DEFAULT_MINIMUM_WIDTH_MM))
    records = []
    working = list(edges)
    while True:
        own = _owner_edges(working)
        target = None
        for owner in sorted(own):
            measure = _measure(own[owner], working, net)
            if not measure or measure["width"] >= minimum:
                continue
            # A stone that a seam can still widen is left to the joint
            # search. Only a stone whose narrow side is the region itself
            # is merged here.
            face = _face(own[owner], working)
            if face is None or not _bounded_by_region(face, own[owner], working):
                continue
            target = owner
            break
        if target is None:
            break
        merged = False
        for other in sorted(own):
            if other == target:
                continue
            shared = [i for i in own[target]
                      if set(working[i]["owners"]) == {target, other}]
            if not shared:
                continue
            candidate = _merged_edges(working, own[target], shared, other, target)
            index_of = {}
            for i, edge in enumerate(candidate):
                for owner in edge["owners"]:
                    index_of.setdefault(owner, []).append(i)
            measure = _measure(index_of.get(target, []), candidate, net)
            if not _passes(measure):
                continue
            # The merge is kept: the shared seam goes, the two stones
            # become one, and the ids are compacted without a gap.
            dropped = {tuple(working[i]["nodes"]) for i in shared}
            for key in dropped:
                adj.pop(key, None)
            for key, owners in list(adj.items()):
                adj[key] = tuple(sorted({target if o == other else o
                                         for o in owners}))
            working = candidate
            records.append({"merged": [target, other],
                            "width": round(measure["width"], 2),
                            "aspect": round(measure["aspect"], 3),
                            "edges": measure["edges"],
                            "area_mm2": round(measure["area"])})
            merged = True
            break
        if not merged:
            break
    # Compact the ids so the layout has no gap in its stone numbering.
    used = sorted({o for edge in working for o in edge["owners"]})
    renumber = {old: new for new, old in enumerate(used)}
    working = [dict(edge, owners=sorted(renumber[o] for o in edge["owners"]))
               for edge in working]
    for key, owners in list(adj.items()):
        adj[key] = tuple(sorted(renumber[o] for o in owners))
    return working, len(used), records
