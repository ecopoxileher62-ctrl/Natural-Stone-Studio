"""Build a single straight edge or broad bend between shared seam junctions."""
from collections import defaultdict
from dataclasses import replace
from hashlib import sha1

import numpy as np
from shapely.geometry import LineString, Point
from shapely.ops import linemerge, unary_union
from shapely.strtree import STRtree

from .topology import SeamChain, SharedSeamTopology, StoneBoundaryUse

# Minimum bow of a fitted shared span against its own chord.  A span that
# falls back to the bare chord reads as a straight line, which the public
# natural curvature rule forbids.
MINIMUM_BOW_RATIO = 0.012


def _fit_span(line, maximum_error, maximum_bow):
    points = np.array(line.coords)
    start, end = points[[0, -1]]
    chord = end - start
    length = np.linalg.norm(chord)
    if length < 100 or len(points) < 3:
        return None
    direction = chord / length
    normal = np.array([-direction[1], direction[0]])
    offsets = points - start
    t = (offsets @ direction) / length
    if np.any(np.diff(t) < -1e-6):
        return None
    basis = 4 * t * (1 - t)
    height = float(np.dot(basis, offsets @ normal) / np.dot(basis, basis))
    height = float(np.clip(height, -length * maximum_bow, length * maximum_bow))
    # A shared seam may never read as a straight line.  When the source span is
    # nearly straight the fitted span keeps a minimum bow instead of snapping
    # back to the bare chord, which used to produce a pure straight seam.
    minimum = MINIMUM_BOW_RATIO * length
    if abs(height) < minimum:
        height = minimum if height >= 0 else -minimum
    samples = np.linspace(0, 1, 17)
    curve = start + samples[:, None] * chord + (4 * samples * (1 - samples) * height)[:, None] * normal
    curve[[0, -1]] = points[[0, -1]]
    candidate = LineString(curve)
    if candidate.hausdorff_distance(line) > min(maximum_error, length * .17):
        return None
    return candidate


def fit_reference_shared_spans(topology, reference_shape):
    """Merge suitable seams per owner pair, preserving junctions and true edge counts."""
    pairs = defaultdict(list)
    seams = dict(topology.seams)
    for seam in seams.values():
        if not seam.is_boundary:
            pairs[tuple(sorted(use.stone_id for use in seam.uses))].append(seam)
    edges_by_stone = {stone: len(uses) for stone, uses in topology.stone_uses.items()}
    originals = list(seams.values())
    tree = STRtree([seam.geometry for seam in originals])
    fitted = []
    # Less convex references permit a little more bow between actual junctions.
    maximum_bow = float(np.clip(.05 + .38 * (1 - reference_shape.solidity), .05, .14))
    for pair, parts in sorted(pairs.items()):
        if len(parts) < 2:
            continue
        merged = linemerge([part.geometry for part in parts])
        lines = [merged] if merged.geom_type == "LineString" else list(merged.geoms)
        for line in lines:
            members = [part for part in parts if line.covers(part.geometry)]
            removed = len(members) - 1
            if removed < 1 or min(edges_by_stone[stone] for stone in pair) - removed < 5:
                continue
            candidate = _fit_span(line, maximum_error=55, maximum_bow=maximum_bow)
            if candidate is None:
                continue
            excluded = {part.seam_id for part in members}
            endpoints = unary_union([Point(candidate.coords[0]).buffer(1e-5),
                                      Point(candidate.coords[-1]).buffer(1e-5)])
            nearby = [originals[i].geometry for i in tree.query(candidate)
                      if originals[i].seam_id not in excluded]
            if any(not candidate.intersection(other).difference(endpoints).is_empty
                   for other in (*nearby, *fitted)):
                continue
            first = members[0]
            forward = line.project(Point(first.geometry.coords[0])) < line.project(Point(first.geometry.coords[-1]))
            seam_id = "R" + sha1(("|".join(pair) + candidate.wkb_hex).encode()).hexdigest()[:12]
            uses = tuple(StoneBoundaryUse(use.stone_id, seam_id, use.direction if forward else -use.direction)
                         for use in first.uses)
            for part in members:
                del seams[part.seam_id]
            seams[seam_id] = SeamChain(seam_id, candidate, "straight" if len(candidate.coords) == 2 else "curved",
                                      source="reference_span_fit", uses=uses)
            for stone in pair:
                edges_by_stone[stone] -= removed
            fitted.append(candidate)
    if not fitted:
        return topology
    uses = {stone: [] for stone in topology.stone_uses}
    for seam in seams.values():
        for use in seam.uses:
            uses[use.stone_id].append(use)
    return replace(topology, seams=seams, stone_uses={stone: tuple(parts) for stone, parts in uses.items()})
