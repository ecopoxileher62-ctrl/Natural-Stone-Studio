#!/usr/bin/env python
"""Does the scale normalisation let a seam repair succeed?

Two thresholds in the frozen chain are absolute millimetres: the registered
seam rule's straight-run floor and the semantic corner rule's merge window.
Both were calibrated against the G0 stone size, so a layout whose stones are
larger fails them for a reason that has nothing to do with its shape.

This script replays the real failing seams of a run with the thresholds
scaled by the same factor as the stones, and reports how many candidates
clear the registered seam gate and keep both owner stones valid.
"""
from __future__ import annotations

import json
import math
import pathlib
import sys
from collections import Counter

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
import seam_quality  # noqa: E402
from natural_stone_studio.core import semantic_geometry as geometry  # noqa: E402
from shared_seam_runtime import thresholds  # noqa: E402


def reference_unit(style):
    """The stone size of the frozen G0 density of this style."""
    from g0_execution_plan import _load_style_cases
    width, height, pieces = _load_style_cases()[style]
    return math.sqrt(width * height / pieces)


def arc(a, b, normal, ratio, points):
    chord = b - a
    length = float(np.linalg.norm(chord))
    sagitta = ratio * length
    if sagitta <= 1e-9 or points < 2:
        return None
    radius = (length * length / 4.0 + sagitta * sagitta) / (2.0 * sagitta)
    centre = (a + b) / 2.0 + normal * (sagitta - radius)
    va = a - centre
    vb = b - centre
    angle_a = float(np.arctan2(va[1], va[0]))
    angle_b = float(np.arctan2(vb[1], vb[0]))
    delta = (angle_b - angle_a + np.pi) % (2 * np.pi) - np.pi
    angles = angle_a + delta * np.linspace(0.0, 1.0, points)
    out = centre + np.column_stack((np.cos(angles) * radius, np.sin(angles) * radius))
    out[0] = a
    out[-1] = b
    return out


def corners_scaled(face, window_mm):
    ring = list(face.exterior.coords)
    points = geometry._collapse_collinear(geometry._clean_ring(ring))
    turns, perimeter = geometry._vertex_turns(points)
    groups = geometry._cluster_convex_turns(turns, perimeter, window_mm)
    return sum(1 for group in groups
               if sum(t for _, t, _ in group) + 1e-12 >= geometry.DEFAULT_MIN_TURN_DEG)


def main():
    run_dir = pathlib.Path(sys.argv[1])
    style = sys.argv[2]
    sample = int(sys.argv[3]) if len(sys.argv) > 3 else 12

    plan = json.loads((run_dir / "scale-plan.json").read_text(encoding="utf-8"))
    factor = plan["unit_mm"] / reference_unit(style)
    print(f"run {run_dir.name} style {style}")
    print(f"  stone unit {plan['unit_mm']:.1f}mm  reference unit {reference_unit(style):.1f}mm"
          f"  -> scale factor {factor:.3f}")

    rules = thresholds(style)
    scaled_rules = dict(rules)
    scaled_rules["long_straight_min_mm"] = rules["long_straight_min_mm"] * factor
    scaled_rules["min_stone_width_mm"] = rules.get("min_stone_width_mm", 0.0) * factor
    window = geometry.DEFAULT_MERGE_WINDOW_MM * factor

    layout = json.loads((run_dir / "layout.json").read_text(encoding="utf-8"))
    geometry_data = json.loads((run_dir / "actual" / "geometry.json").read_text(encoding="utf-8"))
    edges = geometry_data["edges"]
    lines = [LineString(e["points"]) for e in edges]
    incident = {}
    for index, edge in enumerate(edges):
        for owner in edge["owners"]:
            incident.setdefault(owner, []).append(index)

    def owner_ok(owner):
        try:
            row = regions.stone([lines[j] for j in incident[owner]])
        except (ValueError, AssertionError):
            return False
        if row["grade"] is None:
            return False
        corners = corners_scaled(row["face"], window)
        return 5 <= corners <= 8 and 5 <= corners_scaled(row["face"], window) <= 8

    repaired_absolute = repaired_scaled = 0
    total = 0
    for dev in layout["deviations"][:sample]:
        index = dev["edge"]
        original = edges[index]["points"]
        owners = edges[index]["owners"]
        xy = np.asarray(original, dtype=float)
        a, b = xy[0], xy[-1]
        chord = b - a
        length = float(np.linalg.norm(chord))
        normal = np.array([-chord[1], chord[0]]) / length
        total += 1
        found = False
        for ratio in (0.03, 0.05, 0.0626, 0.08, 0.10):
            for points in (13, 25, 41, 65):
                for sign in (1.0, -1.0):
                    candidate = arc(a, b, normal * sign, ratio, points)
                    if candidate is None:
                        continue
                    candidate[0], candidate[-1] = original[0], original[-1]
                    if not seam_quality.seam_metrics(candidate, scaled_rules, style)["passed"]:
                        continue
                    previous = lines[index]
                    lines[index] = LineString(candidate)
                    ok = all(owner_ok(owner) for owner in owners)
                    lines[index] = previous
                    if ok:
                        found = True
                        break
                if found:
                    break
            if found:
                break
        if found:
            repaired_scaled += 1
    print(f"  sampled {total} failing seams: repairable with the scaled thresholds "
          f"{repaired_scaled}/{total}")


if __name__ == "__main__":
    main()
