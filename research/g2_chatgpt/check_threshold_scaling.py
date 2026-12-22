#!/usr/bin/env python
"""Do the frozen gates hold when the thresholds scale with the stone?

Two thresholds in the frozen chain are absolute millimetres rather than
ratios:

  * the registered seam rule's straight-run floor, ``long_straight_min_mm``
  * the semantic corner rule's merge window, ``min_segment_mm``

A layout that only changes size must keep passing, so this script measures
the G0 accepted layout at several scales, first with the absolute thresholds
and then with thresholds that scale with the same factor.
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
from shapely.geometry import LineString
from shapely.geometry.polygon import orient
from shapely.ops import polygonize

HERE = pathlib.Path(__file__).resolve().parent
ROOT = pathlib.Path(__file__).resolve().parents[2]
for _frozen in ("development/records/G0-FIVE-JUNCTIONS",
                "development/records/G0-LIVE-REGION",
                "development/records/AB-VISUAL-RESTORE"):
    sys.path.insert(0, str(ROOT / _frozen))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "development/records/NSS-NATURAL-SEAM-QUALITY-001"))

import seam_quality  # noqa: E402
from natural_stone_studio.core import semantic_geometry as geometry  # noqa: E402


def corner_count(face, window_mm):
    ring = orient(face, 1.0).exterior.coords
    points = geometry._collapse_collinear(geometry._clean_ring(ring))
    turns, perimeter = geometry._vertex_turns(points)
    groups = geometry._cluster_convex_turns(turns, perimeter, window_mm)
    return sum(1 for group in groups
               if sum(t for _, t, _ in group) + 1e-12 >= geometry.DEFAULT_MIN_TURN_DEG)


def main():
    run_dir = pathlib.Path(sys.argv[1])
    style = sys.argv[2]
    scales = [float(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else [1.0, 1.5, 2.0]

    catalog = seam_quality.load_thresholds(
        ROOT / "development/records/NSS-NATURAL-SEAM-QUALITY-001" / "thresholds.json")
    rules = seam_quality.style_thresholds(catalog, style)
    geometry_data = json.loads((run_dir / "actual" / "geometry.json").read_text(encoding="utf-8"))
    edges = geometry_data["edges"]
    origin = np.asarray(edges[0]["points"][0], dtype=float)

    for scale in scales:
        lines = [LineString((np.asarray(e["points"], dtype=float) - origin) * scale + origin)
                 for e in edges]
        incident = {}
        for index, edge in enumerate(edges):
            for owner in edge["owners"]:
                incident.setdefault(owner, []).append(index)
        internal = [index for index, edge in enumerate(edges) if len(edge["owners"]) == 2]

        fixed_fail = scaled_fail = 0
        for index in internal:
            absolute = dict(rules)
            scaled = dict(rules)
            scaled["long_straight_min_mm"] = rules["long_straight_min_mm"] * scale
            if not seam_quality.seam_metrics(lines[index].coords, absolute, style)["passed"]:
                fixed_fail += 1
            if not seam_quality.seam_metrics(lines[index].coords, scaled, style)["passed"]:
                scaled_fail += 1

        hard_fixed = hard_scaled = 0
        hist = {}
        for owner in incident:
            try:
                faces = list(polygonize([lines[j] for j in incident[owner]]))
                if len(faces) != 1:
                    continue
                face = faces[0]
                fixed = corner_count(face, 140.0)
                grown = corner_count(face, 140.0 * scale)
                hist[grown] = hist.get(grown, 0) + 1
                if fixed > 8:
                    hard_fixed += 1
                if grown > 8:
                    hard_scaled += 1
            except Exception:
                continue

        total = len(internal)
        print(f"scale {scale:.1f}  seam failures: absolute {fixed_fail}/{total} "
              f"({fixed_fail * 100 / max(total, 1):.1f}%)  "
              f"scaled {scaled_fail}/{total} ({scaled_fail * 100 / max(total, 1):.1f}%)")
        print(f"          stones over 8 edges: absolute window {hard_fixed}  "
              f"scaled window {hard_scaled}   scaled corner hist {dict(sorted(hist.items()))}")


if __name__ == "__main__":
    main()
