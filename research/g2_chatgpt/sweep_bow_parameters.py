#!/usr/bin/env python
"""Search the bow parameters that keep both owner stones valid.

The frozen stone gate allows 5 to 8 effective edges.  At the larger stock
sizes almost every stone already uses all 8, so a seam repair may only bend
the seam in a way that the owner absorbs without a new semantic corner.

The semantic corner rule groups convex turns that lie within an absolute
140 mm window of the ring, and a group only counts as a corner when its
accumulated turn reaches the threshold.  A bow that is deep enough to break
the straight run but gentle enough that no 140 mm window accumulates the
threshold keeps the owner at its original corner count.

This script sweeps the bow parameters on one real failing seam and reports
which ones clear the registered seam gate and keep both owners valid.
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

import seam_quality  # noqa: E402
import regions  # noqa: E402
from ring_edges import count  # noqa: E402
from shared_seam_runtime import thresholds  # noqa: E402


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


def owner_corners(lines, incident, owner):
    try:
        row = regions.stone([lines[j] for j in incident[owner]])
    except (ValueError, AssertionError):
        return None
    return count(row["face"]), row["measure"].effective_edge_count


def main():
    run_dir = pathlib.Path(sys.argv[1])
    style = sys.argv[2]
    sample = int(sys.argv[3]) if len(sys.argv) > 3 else 3

    rules = thresholds(style)
    layout = json.loads((run_dir / "layout.json").read_text(encoding="utf-8"))
    geometry = json.loads((run_dir / "actual" / "geometry.json").read_text(encoding="utf-8"))
    edges = geometry["edges"]
    lines = [LineString(e["points"]) for e in edges]
    incident = {}
    for index, edge in enumerate(edges):
        for owner in edge["owners"]:
            incident.setdefault(owner, []).append(index)

    ratios = [0.02, 0.025, 0.03, 0.035, 0.04, 0.05, 0.0626, 0.08, 0.10]
    counts = (9, 13, 17, 25, 41, 65, 101)

    for dev in layout["deviations"][:sample]:
        index = dev["edge"]
        original = edges[index]["points"]
        owners = edges[index]["owners"]
        xy = np.asarray(original, dtype=float)
        a, b = xy[0], xy[-1]
        chord = b - a
        length = float(np.linalg.norm(chord))
        normal = np.array([-chord[1], chord[0]]) / length
        print(f"edge {index}  chord {length:.0f}mm  owners {owners}")
        base = []
        for owner in owners:
            base.append(owner_corners(lines, incident, owner))
        print(f"  owners before repair: {base}")
        hits = []
        for sign in (1.0, -1.0):
            for ratio in ratios:
                for count in counts:
                    candidate = arc(a, b, normal * sign, ratio, count)
                    if candidate is None:
                        continue
                    candidate[0], candidate[-1] = original[0], original[-1]
                    metrics = seam_quality.seam_metrics(candidate, rules, style)
                    previous = lines[index]
                    lines[index] = LineString(candidate)
                    after = [owner_corners(lines, incident, o) for o in owners]
                    lines[index] = previous
                    valid = all(x is not None and x[0] <= 8 and x[1] <= 8 for x in after)
                    if metrics["passed"] and valid:
                        hits.append((sign, ratio, count, after))
        if not hits:
            print("  no parameter clears the gate and keeps both owners valid")
        else:
            print(f"  {len(hits)} working settings, first few:")
            for sign, ratio, count, after in hits[:8]:
                print(f"    sign {int(sign):+d} ratio {ratio:.4f} points {count:4d}"
                      f"  owners -> {after}")


if __name__ == "__main__":
    main()
