#!/usr/bin/env python
"""Can a bent seam be absorbed by a stone that already uses 8 edges?

The frozen stone gate allows 5 to 8 effective edges.  At the larger stock
sizes almost every owner already uses all 8, so a repair may only add a
bend whose new turns fall inside an existing semantic corner cluster.  The
cluster rule keeps convex turns that lie within an absolute 140 mm window of
the ring together, so a bend close to an existing junction corner is
absorbed, while a bend in the open span of the seam becomes a new corner.

This script measures, for every real failing seam, how the owner corner
count responds to a bend placed at different positions along the seam.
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
import seam_quality  # noqa: E402
from ring_edges import count  # noqa: E402
from shared_seam_runtime import thresholds  # noqa: E402


def local_bend(a, b, normal, ratio, position, span_ratio, steps=25):
    """A bend confined to a window of the seam, centred at ``position``.

    The rest of the seam stays straight, so the owner's ring only changes
    inside the window.
    """
    chord = b - a
    length = float(np.linalg.norm(chord))
    t = np.linspace(0.0, 1.0, steps)
    # The envelope is zero outside the window and zero at both window ends,
    # so the junctions keep their original direction.
    half = span_ratio / 2.0
    low = max(0.0, position - half)
    high = min(1.0, position + half)
    envelope = np.zeros_like(t)
    inside = (t >= low) & (t <= high)
    if high - low > 1e-9:
        u = (t[inside] - low) / (high - low)
        envelope[inside] = np.sin(np.pi * u) ** 2
    bow = ratio * length * envelope
    candidate = a + np.outer(t, chord) + np.outer(bow, normal)
    candidate[0] = a
    candidate[-1] = b
    return candidate


def main():
    run_dir = pathlib.Path(sys.argv[1])
    style = sys.argv[2]
    sample = int(sys.argv[3]) if len(sys.argv) > 3 else 6

    rules = thresholds(style)
    layout = json.loads((run_dir / "layout.json").read_text(encoding="utf-8"))
    geometry = json.loads((run_dir / "actual" / "geometry.json").read_text(encoding="utf-8"))
    edges = geometry["edges"]
    limits = json.loads((run_dir / "limits.json").read_text(encoding="utf-8"))
    lines = [LineString(e["points"]) for e in edges]
    incident = {}
    for index, edge in enumerate(edges):
        for owner in edge["owners"]:
            incident.setdefault(owner, []).append(index)

    def corners(owner):
        try:
            row = regions.stone([lines[j] for j in incident[owner]])
        except (ValueError, AssertionError):
            return None
        return count(row["face"])

    hits = 0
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
        found = None
        for span in (0.10, 0.20, 0.35, 0.50, 1.0):
            for position in (0.5, 0.35, 0.65, 0.2, 0.8, 0.1, 0.9):
                for ratio in (0.05, 0.0626, 0.08, 0.12):
                    candidate = local_bend(a, b, normal, ratio, position, span)
                    candidate[0], candidate[-1] = original[0], original[-1]
                    metrics = seam_quality.seam_metrics(candidate, rules, style)
                    if not metrics["passed"]:
                        continue
                    previous = lines[index]
                    lines[index] = LineString(candidate)
                    after = [corners(o) for o in owners]
                    lines[index] = previous
                    if all(value is not None and value <= 8 for value in after):
                        found = (span, position, ratio, after)
                        break
                if found:
                    break
            if found:
                break
        if found:
            hits += 1
            print(f"edge {index}: REPAIRED span {found[0]} at {found[1]} "
                  f"ratio {found[2]} -> owners {found[3]}")
        else:
            print(f"edge {index}: no bend keeps both owners at 8 edges")
    print(f"{hits}/{total} failing seams repairable")


if __name__ == "__main__":
    main()
