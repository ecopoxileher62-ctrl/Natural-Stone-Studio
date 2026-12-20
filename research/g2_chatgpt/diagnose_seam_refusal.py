#!/usr/bin/env python
"""Diagnose exactly why a seam repair is refused, on a real failing seam.

For one failing seam this prints, for a range of bow shapes, the registered
gate result and the semantic corner count of both owner stones before and
after the repair.  It separates the two reasons a repair can fail:

  * the seam still does not clear the registered curvature rule, or
  * the owner stone gains a semantic corner and passes 8 effective edges.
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


def main():
    run_dir = pathlib.Path(sys.argv[1])
    style = sys.argv[2]
    index = int(sys.argv[3]) if len(sys.argv) > 3 else 0

    rules = thresholds(style)
    layout = json.loads((run_dir / "layout.json").read_text(encoding="utf-8"))
    geometry = json.loads((run_dir / "actual" / "geometry.json").read_text(encoding="utf-8"))
    edges = geometry["edges"]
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

    def corners(owner):
        try:
            row = regions.stone([lines[j] for j in incident[owner]])
        except (ValueError, AssertionError):
            return None
        return count(row["face"]), row["measure"].effective_edge_count

    print(f"edge {dev['edge']}  chord {length:.0f}mm  owners {owners}")
    print(f"  original failures {dev['failures']}  run {dev['straight_run_mm']:.0f}mm"
          f"  limit {dev['straight_run_limit_mm']:.0f}mm")
    print(f"  owners before: {[corners(o) for o in owners]}")

    for sign in (1.0, -1.0):
        for ratio in (0.02, 0.025, 0.03, 0.04, 0.05, 0.0626, 0.08):
            for points in (13, 25, 41, 65, 101):
                candidate = arc(a, b, normal * sign, ratio, points)
                if candidate is None:
                    continue
                candidate[0], candidate[-1] = original[0], original[-1]
                metrics = seam_quality.seam_metrics(candidate, rules, style)
                previous = lines[dev["edge"]]
                lines[dev["edge"]] = LineString(candidate)
                after = [corners(o) for o in owners]
                lines[dev["edge"]] = previous
                verdict = []
                if not metrics["passed"]:
                    verdict.append("gate:" + ",".join(metrics["failures"]))
                for owner, value in zip(owners, after):
                    if value is None:
                        verdict.append(f"owner{owner}:not_a_stone")
                    elif value[0] > 8 or value[1] > 8:
                        verdict.append(f"owner{owner}:corners={value[0]}:edges={value[1]}")
                if not verdict:
                    print(f"  OK  sign {int(sign):+d} ratio {ratio:.4f} points {points}")
                elif len(verdict) == 1 and "corners" not in verdict[0]:
                    print(f"  gate-only  sign {int(sign):+d} ratio {ratio:.4f} "
                          f"points {points}  owners {after}  {verdict[0]}")
        print("  ---")


if __name__ == "__main__":
    main()
