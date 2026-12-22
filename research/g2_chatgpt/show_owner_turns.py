#!/usr/bin/env python
"""Show the semantic turn structure of an owner stone before and after a repair.

The frozen stone gate allows 5 to 8 effective edges, and the semantic corner
rule groups convex turns inside an absolute 140 mm window.  This script
prints the turn list of both owner stones of one failing seam, before the
repair and after a candidate repair, so the reason a candidate is refused can
be read from the ring itself.
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
from shapely.geometry import LineString

HERE = pathlib.Path(__file__).resolve().parent
ROOT = pathlib.Path(__file__).resolve().parents[2]
for _frozen in ("development/records/G0-FIVE-JUNCTIONS",
                "development/records/G0-LIVE-REGION",
                "development/records/AB-VISUAL-RESTORE"):
    sys.path.insert(0, str(ROOT / _frozen))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "development/records/NSS-NATURAL-SEAM-QUALITY-001"))

import regions  # noqa: E402
from natural_stone_studio.core import semantic_geometry as geometry  # noqa: E402
from ring_edges import count, ring_groups  # noqa: E402
from shared_seam_runtime import thresholds  # noqa: E402

from diagnose_seam_refusal import arc  # noqa: E402


def describe(face):
    ring = list(face.exterior.coords)
    points = geometry._collapse_collinear(geometry._clean_ring(ring))
    turns, perimeter = geometry._vertex_turns(points)
    groups = ring_groups(face)
    return {
        "verts": len(points),
        "perimeter_mm": round(perimeter, 1),
        "corners": count(face),
        "groups": [[round(np.degrees(t), 1) for _, t, _ in g] for g in groups],
        "barriers": [round(np.degrees(t), 1) for _, t, _ in turns if t < -geometry.DEFAULT_MIN_TURN_DEG],
    }


def main():
    run_dir = pathlib.Path(sys.argv[1])
    style = sys.argv[2]
    index = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    ratio = float(sys.argv[4]) if len(sys.argv) > 4 else 0.05
    count_points = int(sys.argv[5]) if len(sys.argv) > 5 else 25

    layout = json.loads((run_dir / "layout.json").read_text(encoding="utf-8"))
    geometry_data = json.loads((run_dir / "actual" / "geometry.json").read_text(encoding="utf-8"))
    edges = geometry_data["edges"]
    lines = [LineString(e["points"]) for e in edges]
    incident = {}
    for position, edge in enumerate(edges):
        for owner in edge["owners"]:
            incident.setdefault(owner, []).append(position)

    dev = layout["deviations"][index]
    original = edges[dev["edge"]]["points"]
    owners = edges[dev["edge"]]["owners"]
    xy = np.asarray(original, dtype=float)
    a, b = xy[0], xy[-1]
    chord = b - a
    length = float(np.linalg.norm(chord))
    normal = np.array([-chord[1], chord[0]]) / length

    print(f"edge {dev['edge']} chord {length:.0f}mm owners {owners}")
    for owner in owners:
        row = regions.stone([lines[j] for j in incident[owner]])
        print(f"  owner {owner} BEFORE {describe(row['face'])}")

    candidate = arc(a, b, normal, ratio, count_points)
    candidate[0], candidate[-1] = original[0], original[-1]
    previous = lines[dev["edge"]]
    lines[dev["edge"]] = LineString(candidate)
    for owner in owners:
        row = regions.stone([lines[j] for j in incident[owner]])
        print(f"  owner {owner} AFTER  {describe(row['face'])}")
    lines[dev["edge"]] = previous


if __name__ == "__main__":
    main()
