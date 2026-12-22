"""Decide whether a partition can be repaired, and repair it when it can.

A layout whose seams cross each other cannot be built: the stone that owns
both crossing seams has no face, so the grader cannot measure it and the
final check rejects the whole layout. The joint search repairs a layout by
sliding a contact along its own source curve and by re-selecting the shape
of an internal seam. Neither of the two reaches every crossing:

* A contact slide moves a contact that is bound to a source curve. A seam
  whose both ends are interior nodes is not touched by any slide.
* A seam re-selection replaces the shape of a seam between its own two
  ends. When the two crossing seams are long enough that every shape the
  variant library offers still crosses the other one, no re-selection
  removes the crossing.

This module therefore does three things, in this order:

1. It measures the crossings of the allocated layout.
2. It tries the frozen seam variant library on the crossing seams and
   keeps a re-selection only when it removes the crossing, introduces no
   new one and leaves every affected stone inside the whole gate set.
3. When a crossing survives and no contact slide can reach it, it reports
   the partition as broken instead of letting the joint search spend its
   whole budget on a layout that can never pass.

The variant library, the gate set and the contact rule are the frozen
ones. Nothing here relaxes a threshold.
"""
from __future__ import annotations

from collections import defaultdict

import numpy as np
from shapely import STRtree
from shapely.geometry import LineString

# The merge window of the frozen semantic edge counter. A source-bound edge
# whose arc does not exceed it is not a slide candidate, so a contact on
# such an edge cannot be moved by the joint search either.
MERGE_WINDOW_MM = 140.0


class PartitionCrossing(ValueError):
    """The partition of the region cannot be built as it stands.

    The layout has a seam crossing that no contact slide and no seam
    re-selection can remove, so the joint search cannot make it pass.
    The caller retries the region with another seed, which is what the
    frozen generator does when a hard gate rejects a seed.
    """

    def __init__(self, crossings, detail=None):
        self.crossings = crossings
        self.detail = detail or {}
        summary = "; ".join(
            f"缝 {c['a']}-{c['b']} 交叉（涉及石材 {c['owners']}）"
            for c in crossings[:4])
        super().__init__(f"分区自交，无法通过任何缝形或接点滑动修复：{summary}")


def _arc_mm(edge):
    """The length of a source-bound edge, which is its source arc."""
    points = np.asarray(edge["points"], dtype=float)
    return float(np.linalg.norm(np.diff(points, axis=0), axis=1).sum())


def movable_contacts(edges):
    """The contacts the joint search is able to move.

    A contact is movable when it is the end of a source-bound edge whose
    arc exceeds the merge window and when another edge shares it. The
    frozen search uses exactly this rule to pick its candidates.
    """
    by_node = defaultdict(list)
    for edge in edges:
        for node in edge["nodes"]:
            by_node[node].append(edge)
    movable = set()
    for edge in edges:
        if not edge.get("source_interval"):
            continue
        if _arc_mm(edge) <= MERGE_WINDOW_MM:
            continue
        for node in edge["nodes"]:
            if len(by_node[node]) > 1:
                movable.add(node)
    return movable


def crossing_pairs(edges):
    """The pairs of edges that cross away from a shared contact.

    Two edges that meet at a contact are not a crossing. Two edges that
    overlap over a length are reported as well. The pairs are found with
    a spatial index, because a region of a few hundred stones has a few
    thousand edges and a full comparison of every pair would cost more
    than the generation it guards.
    """
    lines = [LineString(edge["points"]) for edge in edges]
    if len(lines) < 2:
        return []
    tree = STRtree(lines)
    pairs = []
    for index, edge in enumerate(edges):
        line = lines[index]
        starts = {tuple(np.round(np.asarray(line.coords[0]), 9)),
                  tuple(np.round(np.asarray(line.coords[-1]), 9))}
        for other in tree.query(line, predicate="intersects"):
            other = int(other)
            if other <= index:
                continue
            second = lines[other]
            hit = line.intersection(second)
            if hit.is_empty:
                continue
            if hit.geom_type == "Point":
                point = tuple(np.round(np.asarray(hit.coords[0]), 9))
                ends = {tuple(np.round(np.asarray(second.coords[0]), 9)),
                        tuple(np.round(np.asarray(second.coords[-1]), 9))}
                if point in starts and point in ends:
                    continue
            pairs.append((index, other))
    return pairs


def crossing_records(edges):
    """The crossings of the layout, with the stones they involve."""
    records = []
    for a, b in crossing_pairs(edges):
        records.append({
            "a": a,
            "b": b,
            "owners": sorted(set(edges[a]["owners"]) | set(edges[b]["owners"])),
            "nodes": sorted(set(edges[a]["nodes"]) | set(edges[b]["nodes"])),
        })
    return records


def unrepairable(edges):
    """The crossings that no contact slide can reach.

    A slide moves a contact that is bound to a source curve. When neither
    end of the crossing seam is such a contact, the crossing survives
    every slide the joint search can make.
    """
    movable = movable_contacts(edges)
    out = []
    for record in crossing_records(edges):
        if not set(record["nodes"]) & movable:
            out.append(record)
    return out


def _variants(edge, profile, rng):
    """The seam shapes the frozen library offers for one edge."""
    from field_joint import options
    points = np.asarray(edge["points"], dtype=float)
    shapes = [np.asarray(shape) for shape in
              options({"points": points}, profile, rng,
                      rng.random() < profile["both_sides"])]
    return shapes

def _crosses_any(shape, lines, tree, skip):
    """Whether a candidate shape crosses any other edge of the layout."""
    line = LineString(shape)
    for other in tree.query(line, predicate="intersects"):
        other = int(other)
        if other == skip:
            continue
        other_line = lines[other]
        hit = line.intersection(other_line)
        if hit.is_empty:
            continue
        if hit.geom_type == "Point":
            point = tuple(np.round(np.asarray(hit.coords[0]), 9))
            ends = {tuple(np.round(np.asarray(other_line.coords[0]), 9)),
                    tuple(np.round(np.asarray(other_line.coords[-1]), 9))}
            mine = {tuple(np.round(np.asarray(line.coords[0]), 9)),
                    tuple(np.round(np.asarray(line.coords[-1]), 9))}
            if point in ends and point in mine:
                continue
        return True
    return False


def repair_by_reselection(edges, profile, seed, net):
    """Re-shape the crossing seams until the crossing is gone.

    Only a re-selection that removes the crossing, introduces no new one
    and leaves every stone it touches inside the whole gate set is kept.
    The rest of the layout is not touched.

    A profile without the seam library, or a layout the library cannot
    re-shape, leaves the layout alone: the guard then reports the
    partition instead of changing a layout it cannot vouch for.
    """
    try:
        from joint_select import gate_for_owners
    except ImportError:
        return edges, False

    rng = np.random.default_rng(seed)
    working = [dict(edge) for edge in edges]
    changed = False
    for _ in range(4):
        pairs = crossing_pairs(working)
        if not pairs:
            break
        lines = [LineString(edge["points"]) for edge in working]
        tree = STRtree(lines)
        progress = False
        for a, b in pairs:
            owners = sorted(set(working[a]["owners"]) | set(working[b]["owners"]))
            try:
                variants_a = _variants(working[a], profile, rng)
                variants_b = _variants(working[b], profile, rng)
            except (ImportError, KeyError, ValueError):
                return working, changed
            best = None
            for shape in variants_a:
                if _crosses_any(shape, lines, tree, a):
                    continue
                candidate = [dict(edge) for edge in working]
                candidate[a] = dict(candidate[a], points=shape.tolist())
                if crossing_pairs(candidate):
                    continue
                if gate_for_owners(candidate, owners, net):
                    continue
                best = ("a", shape)
                break
            if best is None:
                for shape in variants_b:
                    if _crosses_any(shape, lines, tree, b):
                        continue
                    candidate = [dict(edge) for edge in working]
                    candidate[b] = dict(candidate[b], points=shape.tolist())
                    if crossing_pairs(candidate):
                        continue
                    if gate_for_owners(candidate, owners, net):
                        continue
                    best = ("b", shape)
                    break
            if best is None:
                continue
            which, shape = best
            working[which] = dict(working[which], points=shape.tolist())
            changed = True
            progress = True
            break
        if not progress:
            break
    return working, changed


def guard_partition(edges, profile, seed, net, unit=None):
    """The layout to continue with, or a refusal to continue.

    The layout is returned unchanged when it has no crossing. A crossing
    that the frozen seam library can remove is repaired first. A crossing
    that no contact slide can reach is refused, because the joint search
    cannot make such a layout pass and would spend its whole budget on it.
    """
    records = crossing_records(edges)
    if not records:
        return edges
    repaired, changed = repair_by_reselection(edges, profile, seed, net)
    if changed and not crossing_records(repaired):
        return repaired
    broken = unrepairable(edges)
    if broken:
        raise PartitionCrossing(broken, {"unit": unit})
    return repaired if changed else edges
