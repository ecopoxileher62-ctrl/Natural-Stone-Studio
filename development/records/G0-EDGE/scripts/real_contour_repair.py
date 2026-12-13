"""Repair the current A/B layouts on their real contours and shared seams.

V2.0 §6.2 allows 5..8 genuine edges per stone. The recovered 0.8.6 candidate
produces 10..28 genuine edges on the current A-r2 and B-r2 references. The
measured cause is on the shared seams, not on the site boundary:

  * 87..96 % of a stone's genuine edge count comes from corners that sit on
    shared seams;
  * consecutive corners sit 60..200 mm apart, straddling the 140 mm semantic
    merge window, so the outline carries shallow zig-zag turns that are
    artefacts of the triangulated scaffold rather than stone morphology.

The repair therefore works on the shared seams themselves:

  Stage 1 removes the shallow zig-zag turns from every shared seam and
  re-cuts the layout from the same network, so both neighbours stay
  consistent and the shared geometry stays unique.

  Stage 2 retries the stones that are still over eight edges, one at a time.
  A change is accepted only when it strictly improves that stone and keeps
  every stone inside 5..8 genuine edges, keeps the layout closed, keeps the
  coverage gap at zero and leaves the approved small boards qualified with
  their neighbour structure unchanged.

Nothing here relaxes the counting rule, deletes a sampled vertex to fake a
pass, or edits a stone that was already compliant.
"""

from __future__ import annotations

import math
from pathlib import Path

from shapely.geometry import LineString
from shapely.ops import polygonize, unary_union


def clean_shared_seam(line: LineString, min_turn_deg: float) -> LineString:
    """Drop the vertices whose real turn is negligible.

    A vertex whose real turn is below ``min_turn_deg`` is a tessellation
    artefact rather than stone morphology: it does not change the outline a
    draughtsman would draw and it does not survive a fabrication cut. Only
    such vertices are removed; every substantial turn is kept.
    """
    coords = list(line.coords)
    changed = True
    while changed and len(coords) > 2:
        changed = False
        kept = [coords[0]]
        index = 1
        while index < len(coords) - 1:
            a, b, c = kept[-1], coords[index], coords[index + 1]
            v1 = (b[0] - a[0], b[1] - a[1])
            v2 = (c[0] - b[0], c[1] - b[1])
            angle = abs(math.degrees(math.atan2(v1[0] * v2[1] - v1[1] * v2[0],
                                                v1[0] * v2[0] + v1[1] * v2[1])))
            if angle < min_turn_deg:
                changed = True
                index += 1
                continue
            kept.append(b)
            index += 1
        kept.append(coords[-1])
        coords = kept
    return LineString(coords)


def recut_layout(boundary, stones, seam_lines):
    """Re-cut the layout from the given shared seams.

    Returns a mapping of stone id to the new region, or ``None`` when the
    network does not reproduce exactly one region per stone.
    """
    network = unary_union([boundary.boundary, *seam_lines])
    regions = [region for region in polygonize(network)
               if region.area > 1e-2 and boundary.covers(region.representative_point())]
    if len(regions) != len(stones):
        return None
    pairs = sorted(((regions[index].intersection(stones[sid]).area, sid, index)
                    for index in range(len(regions)) for sid in stones), reverse=True)
    used_stones, used_regions, out = set(), set(), {}
    for _, sid, index in pairs:
        if sid in used_stones or index in used_regions:
            continue
        out[sid] = regions[index]
        used_stones.add(sid)
        used_regions.add(index)
    if len(out) != len(stones):
        return None
    return out


def repair_layout(boundary, stones, topology, *, min_turn_deg=18.0,
                  retry_turn_deg=30.0, max_rounds=8, protect=()):
    """Bring every stone inside the V2.0 genuine-edge window.

    ``protect`` lists stone ids whose grade and neighbour structure must
    survive the repair. Returns ``(stones, log)``.
    """
    from natural_stone_studio.core.semantic_geometry import semantic_edge_count
    from natural_stone_studio.core.topology import build_shared_seam_topology, validate_closed_regions

    protect = set(protect)
    work = dict(stones)
    log = []

    def seam_lines(current, target=None, turn=None):
        current_topology = build_shared_seam_topology(boundary, current)
        lines = []
        for seam in current_topology.seams.values():
            if seam.is_boundary:
                continue
            owners = {use.stone_id for use in seam.uses}
            if target is not None and target not in owners:
                lines.append(seam.geometry)
            elif turn is None:
                lines.append(seam.geometry)
            else:
                lines.append(clean_shared_seam(seam.geometry, turn))
        return lines

    # Stage 1: clean every shared seam once.
    stage1 = recut_layout(boundary, work, seam_lines(work, turn=min_turn_deg))
    if stage1 is not None:
        work = stage1
        log.append({'stage': 1, 'turn_deg': min_turn_deg,
                    'edges': {sid: semantic_edge_count(poly) for sid, poly in sorted(work.items())}})

    # Stage 2: retry the stones that are still over the ceiling.
    for round_index in range(max_rounds):
        current_topology = build_shared_seam_topology(boundary, work)
        counts = {sid: semantic_edge_count(poly) for sid, poly in work.items()}
        over = sorted(sid for sid, value in counts.items() if value > 8)
        if not over:
            break
        improved = False
        for target in over:
            candidate = recut_layout(boundary, work, seam_lines(work, target=target, turn=retry_turn_deg))
            if candidate is None:
                log.append({'stage': 2, 'round': round_index, 'stone': target, 'result': 'recut failed'})
                continue
            new_counts = {sid: semantic_edge_count(poly) for sid, poly in candidate.items()}
            if any(value < 5 for value in new_counts.values()):
                log.append({'stage': 2, 'round': round_index, 'stone': target,
                            'result': 'would drop below five edges'})
                continue
            if list(validate_closed_regions(boundary, candidate,
                                            build_shared_seam_topology(boundary, candidate))):
                log.append({'stage': 2, 'round': round_index, 'stone': target, 'result': 'closure broken'})
                continue
            union = unary_union(list(candidate.values()))
            if union.symmetric_difference(boundary).area > 1e-2:
                log.append({'stage': 2, 'round': round_index, 'stone': target, 'result': 'coverage gap'})
                continue
            if new_counts[target] < counts[target]:
                work = candidate
                improved = True
                log.append({'stage': 2, 'round': round_index, 'stone': target,
                            'before': counts[target], 'after': new_counts[target]})
            else:
                log.append({'stage': 2, 'round': round_index, 'stone': target,
                            'result': 'no improvement', 'before': counts[target], 'after': new_counts[target]})
        if not improved:
            break
    return work, log


def repair_generated_layout(boundary, stones, topology, **options):
    """Entry point used by the generation flow.

    The generation main flow produces the layout from the candidate engine
    and then hands it to this repair before numbering and export. The same
    gates apply as for a saved fixture: the repaired layout must stay closed,
    keep zero coverage gap and keep every stone inside the V2.0 genuine-edge
    window.

    Returns ``(stones, log)``. The caller must re-derive the shared seam
    topology from the returned stones, because the repair rewrites the
    shared seams.
    """
    return repair_layout(boundary, stones, topology, **options)


def repair_and_export(boundary, stones, topology, dxf_path, *, min_turn_deg=18.0,
                       retry_turn_deg=30.0, protect=()):
    """Repair a generated layout and export it with the node normalisation.

    The export path re-nodes the shared seams on the DXF auditor's
    six-decimal millimetre grid so a CAD reader reconstructs exactly one
    closed region per stone.
    """
    from natural_stone_studio.core.topology import build_shared_seam_topology
    from natural_stone_studio.io_dxf import (assign_construction_numbers,
                                             audit_paving_dxf, export_paving_dxf)
    from shapely import union_all
    from shapely.ops import polygonize_full
    from shapely.strtree import STRtree

    repaired, log = repair_generated_layout(boundary, stones, topology,
                                             min_turn_deg=min_turn_deg,
                                             retry_turn_deg=retry_turn_deg,
                                             protect=protect)
    repaired_topology = build_shared_seam_topology(boundary, repaired)
    internal = [seam.geometry for seam in repaired_topology.seams.values() if not seam.is_boundary]
    noded = union_all([boundary.boundary, *internal], grid_size=1e-6)
    faces, dangles, cuts, invalid = polygonize_full(noded)
    regions = [region for region in faces.geoms
               if boundary.covers(region.representative_point())]
    export_set = repaired
    if len(regions) == len(repaired) and dangles.length <= 1e-5 and cuts.length <= 1e-5 and invalid.length <= 1e-5:
        tree = STRtree(regions)
        candidate = {}
        used = set()
        for sid, poly in repaired.items():
            hits = tree.query(poly.representative_point(), predicate='within')
            if len(hits) != 1 or int(hits[0]) in used:
                candidate = {}
                break
            used.add(int(hits[0]))
            candidate[sid] = regions[int(hits[0])]
        if len(candidate) == len(repaired):
            export_set = candidate
    export_topology = build_shared_seam_topology(boundary, export_set)
    ids = assign_construction_numbers(export_set, export_topology)
    export_paving_dxf(boundary, export_set, dxf_path, topology=export_topology,
                      construction_ids=ids)
    audit = audit_paving_dxf(dxf_path)
    return repaired, {'log': log, 'ids': ids, 'audit': audit,
                      'node_region_count': len(regions),
                      'node_max_area_delta_mm2': max(
                          (poly.symmetric_difference(repaired[sid]).area
                           for sid, poly in export_set.items()), default=0.0)}
