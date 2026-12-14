"""Explain why a stone still counts too many semantic edges.

The locked counter clusters consecutive convex turns, but a cluster breaks
once the distance from its first turn exceeds the 140 mm window. This probe
reports, for a stone that exceeds the ceiling, its real edges, their arc
lengths, and the corner clusters the counter actually produces, so the
cause of a ninth edge is a measurement rather than an assumption.

Usage:
    py -3.12 probe_edges.py <fixture.dxf> <seed> [stone_id]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from shapely.affinity import translate

HERE = Path(__file__).resolve().parent
for extra in (HERE.parent / "G0-FIVE-JUNCTIONS",
              HERE.parent / "AB-VISUAL-RESTORE",
              HERE.parent / "G0-BOUNDARY-PROTOTYPE"):
    sys.path.insert(0, str(extra))

import ezdxf  # noqa: E402
from native import collect, outline  # noqa: E402
from regions import partition  # noqa: E402
from ring_edges import count, ring_groups  # noqa: E402
from shapely.geometry import LineString  # noqa: E402

SUPPORT = HERE.parent / "G0-CURVE-SUPPORT"
PROFILES = HERE.parent / "G0-FIVE-JUNCTIONS" / "profiles.json"


def main() -> int:
    fixture = Path(sys.argv[1])
    seed = int(sys.argv[2])
    wanted = int(sys.argv[3]) if len(sys.argv) > 3 else None
    doc = ezdxf.readfile(fixture)
    curves = collect(doc.modelspace())
    original, _ = outline(curves)
    origin = np.array(original.bounds[:2])
    domain = translate(original, *-origin)
    profile = json.loads(PROFILES.read_bytes())["A"]
    pts, adj, areas, unit, route = partition(domain, 38, seed, profile, 10 ** 12)
    keys = list(adj.keys())
    for i in range(38):
        owned = [j for j, o in enumerate(adj.values()) if i in o]
        lines = [LineString(pts[list(keys[j])]) for j in owned]
        from shapely.ops import polygonize_full
        polys, cuts, dangles, invalid = polygonize_full(lines)
        if len(polys.geoms) != 1 or not (cuts.is_empty and dangles.is_empty and invalid.is_empty):
            continue
        face = polys.geoms[0]
        n = count(face)
        if n <= 8:
            continue
        if wanted is not None and i != wanted:
            continue
        groups = ring_groups(face)
        print(f"stone {i}: semantic count={n} real edges={len(face.exterior.coords)-1}")
        for g in groups:
            span = g[-1][0] - g[0][0]
            print(f"   cluster: turns={len(g)} arc_span={span:.1f}mm "
                  f"total_turn={sum(t for _, t, _ in g):.3f}deg")
        print(f"   real edge lengths: "
              f"{[round(float(l.length), 1) for l in lines]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
