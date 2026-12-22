#!/usr/bin/env python
"""Check that the scale-aware gates accept what the frozen gates accept.

The frozen stone gate reads three things: the grade of the stone, its
semantic edge count and its circular edge count.  All three belong to the
stone size they were calibrated for.  This script measures the same gate on
the accepted G0 layout and on a larger run, with the frozen numbers and with
the scaled numbers, and reports the same three values.

The point of the check is that the scaled gate must accept exactly the
layouts the frozen gate accepts at the reference size, so a layout that only
changed size is not refused for a reason that has nothing to do with its
shape.
"""
from __future__ import annotations

import json
import pathlib
import sys
from collections import Counter

import numpy as np
from shapely.geometry import LineString
from shapely.geometry.polygon import orient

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


def corner_counts(face, window_mm):
    """The two edge counts of the frozen gate, in the given merge window.

    The frozen gate reads the semantic edge count and the circular edge
    count.  Both cluster convex turns inside one window of the ring, and the
    two rules differ in where they start scanning and in how they treat a
    concave turn.  Both are measured here with the same window.
    """
    ring = list(orient(face, 1.0).exterior.coords)
    points = geometry._collapse_collinear(geometry._clean_ring(ring))
    turns, perimeter = geometry._vertex_turns(points)
    semantic = sum(1 for group in geometry._cluster_convex_turns(turns, perimeter, window_mm)
                   if sum(t for _, t, _ in group) + 1e-12 >= geometry.DEFAULT_MIN_TURN_DEG)

    barriers = [i for i, (_, t, _) in enumerate(turns) if t < -geometry.DEFAULT_MIN_TURN_DEG]
    if barriers:
        anchor = min(barriers, key=lambda i: turns[i][1:])
    else:
        positive = [i for i, (_, t, _) in enumerate(turns) if t > 0]
        gaps = [(round((turns[j][0] - turns[i][0]) % perimeter, 9),
                 turns[j][1], turns[j][2], j)
                for i, j in zip(positive[-1:] + positive, positive)]
        anchor = max(gaps)[-1]
    from math import hypot
    rotated = turns[anchor:] + turns[:anchor]
    shifted, lengths, position = [], [], 0.0
    for (_, angle, xy), (_, _, nxt) in zip(rotated, rotated[1:] + rotated[:1]):
        shifted.append((position, angle, xy))
        lengths.append(hypot(nxt[0] - xy[0], nxt[1] - xy[1]))
        position += lengths[-1]
    perimeter = sum(lengths)
    if not barriers:
        clusters = geometry._cluster_convex_turns(shifted, perimeter, window_mm)
    else:
        clusters = []
        group = []
        for s, angle, xy in shifted:
            if angle < -geometry.DEFAULT_MIN_TURN_DEG:
                group = []
            elif angle > 0:
                if not group or s - group[0][0] > window_mm + 1e-9:
                    group = []
                    clusters.append(group)
                group.append((s, angle, xy))
    circular = sum(sum(t for _, t, _ in group) + 1e-12 >= geometry.DEFAULT_MIN_TURN_DEG
                   for group in clusters)
    return semantic, circular


def main():
    reference_dir = pathlib.Path(sys.argv[1])
    larger_dir = pathlib.Path(sys.argv[2])
    factor = float(sys.argv[3])

    for label, run_dir, scale in (("reference", reference_dir, 1.0),
                                  ("larger", larger_dir, factor)):
        geometry_data = json.loads((run_dir / "actual" / "geometry.json").read_text(encoding="utf-8"))
        edges = geometry_data["edges"]
        lines = [LineString(e["points"]) for e in edges]
        incident = {}
        for index, edge in enumerate(edges):
            for owner in edge["owners"]:
                incident.setdefault(owner, []).append(index)
        frozen_hist = Counter()
        scaled_hist = Counter()
        frozen_hard = scaled_hard = 0
        for owner in incident:
            try:
                row = regions.stone([lines[j] for j in incident[owner]])
            except (ValueError, AssertionError):
                continue
            semantic, circular = corner_counts(row["face"], 140.0)
            frozen_hist[(semantic, circular)] += 1
            if not (5 <= semantic <= 8 and 5 <= circular <= 8):
                frozen_hard += 1
            semantic, circular = corner_counts(row["face"], 140.0 * scale)
            scaled_hist[(semantic, circular)] += 1
            if not (5 <= semantic <= 8 and 5 <= circular <= 8):
                scaled_hard += 1
        print(f"{label} ({run_dir.name}): stones {sum(frozen_hist.values())}")
        print(f"   frozen window 140mm: over the 5-to-8 range {frozen_hard}")
        print(f"   scaled window {140.0 * scale:.0f}mm: over the 5-to-8 range {scaled_hard}")
        print(f"   frozen pairs {dict(sorted(frozen_hist.items()))}")
        print(f"   scaled pairs {dict(sorted(scaled_hist.items()))}")


if __name__ == "__main__":
    main()
