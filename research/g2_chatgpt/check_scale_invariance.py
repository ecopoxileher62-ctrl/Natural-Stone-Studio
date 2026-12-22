#!/usr/bin/env python
"""Are the frozen gates scale invariant?

The G0 acceptance was measured on one layout at one stone size.  The stock
size is a variable, so the same layout scaled up must still pass, otherwise
the registered thresholds are tied to one absolute stone size.

This script takes an accepted run, scales every coordinate about the layout
origin, and measures the gates again:

  * the registered seam rule, through the public ``seam_metrics``;
  * the frozen stone gate, through the semantic corner count.

A layout that fails after a pure scale-up shows that the thresholds, not the
generator, decide the outcome.
"""
from __future__ import annotations

import json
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
from ring_edges import count  # noqa: E402
from shared_seam_runtime import thresholds  # noqa: E402


def measure(scale, edges, rules, style):
    origin = np.array(edges[0]["points"][0], dtype=float)
    lines = []
    for edge in edges:
        points = np.asarray(edge["points"], dtype=float)
        lines.append(LineString((points - origin) * scale + origin))
    incident = {}
    for index, edge in enumerate(edges):
        for owner in edge["owners"]:
            incident.setdefault(owner, []).append(index)

    internal = [index for index, edge in enumerate(edges) if len(edge["owners"]) == 2]
    seam_fail = 0
    failures = Counter()
    for index in internal:
        metrics = seam_quality.seam_metrics(lines[index].coords, rules, style)
        if not metrics["passed"]:
            seam_fail += 1
            for name in metrics["failures"]:
                failures[name] += 1

    corner_hist = Counter()
    hard = 0
    for owner in incident:
        try:
            row = regions.stone([lines[j] for j in incident[owner]])
        except (ValueError, AssertionError):
            corner_hist["ERR"] += 1
            continue
        corners = count(row["face"])
        corner_hist[corners] += 1
        if row["hard"]:
            hard += 1
    return {
        "scale": scale,
        "internal_seams": len(internal),
        "seam_failures": seam_fail,
        "seam_failure_rate": round(seam_fail / max(len(internal), 1) * 100, 1),
        "failure_kinds": dict(failures),
        "stones": len(corner_hist),
        "hard_stones": hard,
        "corner_hist": dict(sorted((str(k), v) for k, v in corner_hist.items())),
    }


def main():
    run_dir = pathlib.Path(sys.argv[1])
    style = sys.argv[2]
    scales = [float(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else [1.0, 1.5, 2.0]

    rules = thresholds(style)
    geometry = json.loads((run_dir / "actual" / "geometry.json").read_text(encoding="utf-8"))
    edges = geometry["edges"]
    print(f"run {run_dir.name} style {style} stones {geometry['stones']}")
    for scale in scales:
        result = measure(scale, edges, rules, style)
        print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
