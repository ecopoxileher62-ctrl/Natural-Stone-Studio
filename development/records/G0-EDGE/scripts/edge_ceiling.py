"""Edge-ceiling and export fixes for the recovered 0.8.6 candidate.

This module is the production-side counterpart of the diagnostics in
``development/records/G0-GROWTH``. Every install verifies that the 0.8.6
source still matches the audited text before patching and refuses to
continue on any mismatch. The recovery archive is never modified.

Findings that motivate each install (all measured on the real current A-r2
and B-r2 six square metre fixtures, see
``development/records/G0-EDGE/README.md``):

1. ``install_edge_ceiling`` — V2.0 §6.2 allows 5..8 genuine edges per
   stone. The candidate configures ``maximum_semantic_edges = 9`` and applies
   the ceiling only as a soft score term, so stones with 10..28 genuine
   edges survive generation. Measured: 87..96 % of a stone's genuine edge
   count comes from corners that sit on shared seams, and consecutive
   corners sit 60..200 mm apart, straddling the 140 mm semantic merge
   window. The outline therefore carries shallow zig-zag turns that are
   artefacts of the triangulated scaffold rather than stone morphology.

   The install raises the ceiling to the V2.0 value and rejects a merge that
   would exceed it. The rejection is applied inside the candidate's own
   growth loop, so the engine searches for a different contour instead of
   the geometry being repaired afterwards.

2. ``install_seam_edge_ceiling`` — the shared-seam shaping stage checks the
   lower edge bound but never the upper one, so a shaping pass that would
   push a stone past eight genuine edges is accepted.

3. ``install_dxf_node_normalisation`` — the export layer rebuilds the
   written shared-seam polylines on one 1e-6 mm grid. A CAD reader that
   rebuilds the paving regions from the written polylines otherwise finds a
   sliver region with no stone whenever two seams meet at coordinates that
   differ only in their last floating-point bits.
"""

from __future__ import annotations

import inspect
from dataclasses import replace


# --------------------------------------------------------------------------
# 1. V2.0 effective-edge ceiling in the growth loop
# --------------------------------------------------------------------------

EDGE_CEILING_CHANGES = (
    # Growth: a merge that would push the stone past the V2.0 ceiling is
    # rejected outright, so the search looks for a different contour.
    (
        """                edge_count = _semantic_vertices(merged)
                score += max(0, cfg.minimum_semantic_edges-edge_count) * 2.5
                score += max(0, edge_count-cfg.maximum_semantic_edges) * 1.25
                candidates.append((score,j,merged))""",
        """                edge_count = _semantic_vertices(merged)
                if edge_count > cfg.maximum_semantic_edges:
                    # V2.0 §6.2 allows 5..8 genuine edges. A merge beyond the
                    # ceiling is rejected so the search continues with a
                    # different contour.
                    continue
                score += max(0, cfg.minimum_semantic_edges-edge_count) * 2.5
                score += max(0, edge_count-cfg.maximum_semantic_edges) * 1.25
                candidates.append((score,j,merged))""",
    ),
    # Fabrication finalization: the same rejection for the second growth loop
    # that resolves under-edge and undersized stones.
    (
        """                    edge_count = _semantic_vertices(merged)
                    _, short_side = _stock_dimensions(merged)
                    score += max(0, cfg.minimum_semantic_edges-edge_count) * 2.5""",
        """                    edge_count = _semantic_vertices(merged)
                    if edge_count > cfg.maximum_semantic_edges:
                        continue
                    _, short_side = _stock_dimensions(merged)
                    score += max(0, cfg.minimum_semantic_edges-edge_count) * 2.5""",
    ),
)

EDGE_CEILING_REPAIR_CHANGE = (
    # The repair pass must not produce an over-ceiling stone either.
    """        valid = (edges >= cfg.minimum_semantic_edges
                 and aspect <= cfg.max_aspect_ratio + 1e-6 and stock_ok)""",
    """        valid = (cfg.minimum_semantic_edges <= edges <= cfg.maximum_semantic_edges
                 and aspect <= cfg.max_aspect_ratio + 1e-6 and stock_ok)""",
)


def install_edge_ceiling(module):
    """Apply the V2.0 edge ceiling to the candidate generator."""
    source = inspect.getsource(module.generate_global_graph)
    for old, new in EDGE_CEILING_CHANGES:
        if source.count(old) != 1:
            raise ValueError('Edge-ceiling source must match the verified 0.8.6 candidate')
        source = source.replace(old, new)
    exec(compile(source, '<isolated edge-ceiling install>', 'exec'), vars(module))

    repair_source = inspect.getsource(module._repair_invalid_faces)
    old, new = EDGE_CEILING_REPAIR_CHANGE
    if repair_source.count(old) != 1:
        raise ValueError('Edge-ceiling repair source must match the verified 0.8.6 candidate')
    repair_source = repair_source.replace(old, new)
    exec(compile(repair_source, '<isolated edge-ceiling repair install>', 'exec'), vars(module))
    return source


def edge_ceiling_config(config, ceiling=8):
    """Return a config whose edge ceiling matches V2.0 §6.2."""
    return replace(config, maximum_semantic_edges=ceiling)


# --------------------------------------------------------------------------
# 2. Shared-seam shaping ceiling
# --------------------------------------------------------------------------

SEAM_SIGNATURE_CHANGE = (
    """                        max_aspect_ratio=2.6, max_stock_length_mm=1800.0,
                        max_stock_width_mm=1200.0, min_stock_width_mm=200.0,
                        min_effective_edges=5) -> SeamShapeResult:""",
    """                        max_aspect_ratio=2.6, max_stock_length_mm=1800.0,
                        max_stock_width_mm=1200.0, min_stock_width_mm=200.0,
                        min_effective_edges=5, max_effective_edges=8) -> SeamShapeResult:""",
)

SEAM_CEILING_CHANGE = (
    """            if semantic_edge_count(stone) < min_effective_edges:
                hard_failures.append(f"{sid}:UNDER_EFFECTIVE_EDGES")""",
    """            if semantic_edge_count(stone) < min_effective_edges:
                hard_failures.append(f"{sid}:UNDER_EFFECTIVE_EDGES")
            if semantic_edge_count(stone) > max_effective_edges:
                hard_failures.append(f"{sid}:OVER_EFFECTIVE_EDGES")""",
)


def install_seam_edge_ceiling(module):
    """Reject a shared-seam shaping pass that exceeds the V2.0 edge ceiling."""
    source = inspect.getsource(module.shape_shared_seams)
    for old, new in (SEAM_SIGNATURE_CHANGE, SEAM_CEILING_CHANGE):
        if source.count(old) != 1:
            raise ValueError('Seam-ceiling source must match the verified 0.8.6 candidate')
        source = source.replace(old, new)
    exec(compile(source, '<isolated seam-ceiling install>', 'exec'), vars(module))
    return source


# --------------------------------------------------------------------------
# 3. DXF node normalisation at the export layer
# --------------------------------------------------------------------------

DXF_NORMALISATION_SOURCE = '''

def _normalise_nodes(geometry, grid_mm=1e-6):
    """Snap shared-seam vertices onto one fixed millimetre grid.

    CAD readers rebuild the paving regions from the written polylines. Two
    seams that meet at coordinates differing only in their last floating
    point bits produce a sliver region that has no stone. Rebuilding every
    shared seam on one grid keeps a single node per junction.
    """
    from shapely.geometry import LineString
    coords = [(round(x / grid_mm) * grid_mm, round(y / grid_mm) * grid_mm)
              for x, y in geometry.coords]
    out = [coords[0]]
    for point in coords[1:]:
        if point != out[-1]:
            out.append(point)
    if len(out) < 2:
        return geometry
    return LineString(out)


def _normalised_shared_seams(topology):
    """Rebuild the internal shared seams on a common node grid.

    Only the written node positions change. Stone geometry, seam ownership
    and numbering are untouched, so every exported region still corresponds
    one to one with a generated stone.
    """
    lines = [_normalise_nodes(seam.geometry)
             for seam in topology.seams.values() if not seam.is_boundary]
    return lines
'''


def install_dxf_node_normalisation(module):
    """Add the shared-seam node normalisation used by the export layer."""
    if hasattr(module, '_normalise_nodes'):
        return module
    exec(compile(DXF_NORMALISATION_SOURCE, '<isolated DXF node normalisation>', 'exec'), vars(module))
    return module
