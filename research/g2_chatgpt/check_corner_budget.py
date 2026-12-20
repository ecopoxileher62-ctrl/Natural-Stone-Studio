#!/usr/bin/env python
"""How much corner budget does a run have for bending its seams?

The frozen stone gate allows a stone 5 to 8 effective edges.  A bend in a
shared seam adds a convex turn to one owner and takes it away from the
other, so the owner that is already at 8 edges cannot take the bend and the
seam stays straight.  A straight seam fails the registered curvature rule.

This script measures, for a run, how many owners have room for one more
corner, and how the seam failures relate to that room.  The number is the
answer to whether a seam can be repaired at all.
"""
from __future__ import annotations

import json
import pathlib
import sys
from collections import Counter

HERE = pathlib.Path(__file__).resolve().parent
ROOT = pathlib.Path(__file__).resolve().parents[2]
for _frozen in ("development/records/G0-FIVE-JUNCTIONS",
                "development/records/G0-LIVE-REGION",
                "development/records/AB-VISUAL-RESTORE"):
    sys.path.insert(0, str(ROOT / _frozen))
sys.path.insert(0, str(HERE))

import regions  # noqa: E402
from ring_edges import count  # noqa: E402
from shapely.geometry import LineString  # noqa: E402


def main():
    run_dir = pathlib.Path(sys.argv[1])
    geometry = json.loads((run_dir / "actual" / "geometry.json").read_text(encoding="utf-8"))
    layout = json.loads((run_dir / "layout.json").read_text(encoding="utf-8"))
    edges = geometry["edges"]
    lines = [LineString(e["points"]) for e in edges]
    incident = {}
    for index, edge in enumerate(edges):
        for owner in edge["owners"]:
            incident.setdefault(owner, []).append(index)

    corners = {}
    for owner in incident:
        try:
            row = regions.stone([lines[j] for j in incident[owner]])
        except (ValueError, AssertionError):
            continue
        corners[owner] = count(row["face"])
    hist = Counter(corners.values())
    total = sum(hist.values())
    room = sum(v for k, v in hist.items() if k <= 7)
    print(f"run {run_dir.name}")
    print(f"  owners {total}  corner histogram {dict(sorted(hist.items()))}")
    print(f"  owners with room for one more corner: {room}/{total} "
          f"({room * 100 // max(total, 1)}%)")
    at_ceiling = hist.get(8, 0)
    print(f"  owners at the 8-edge ceiling: {at_ceiling}/{total} "
          f"({at_ceiling * 100 // max(total, 1)}%)")

    internal = [i for i, e in enumerate(edges)
                if len(e["owners"]) == 2 and not e.get("source_interval")]
    deviations = set(d["edge"] for d in (layout.get("deviations") or []))
    failing = [i for i in internal if i in deviations]
    saturated = 0
    for index in failing:
        owners = edges[index]["owners"]
        if all(corners.get(owner, 8) >= 8 for owner in owners):
            saturated += 1
    print(f"  failing seams {len(failing)}/{len(internal)}; "
          f"of those, {saturated} have both owners at the ceiling "
          f"({saturated * 100 // max(len(failing), 1)}%)")


if __name__ == "__main__":
    main()
