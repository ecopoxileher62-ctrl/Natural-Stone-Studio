"""Diagnose whether the 120 m2 edge-overflow failures are budget or geometry.

The frozen ``split_overflow_stones`` carries a 60 second execution budget
that is meant for the small accepted cases. On a 120 m2 field the layout
holds several hundred stones, and each candidate cut also runs the whole
junction audit over the layout, so the budget can expire before every
overflowing stone is examined.

This script re-runs the frozen split on the real generated layout with a
larger budget and reports what actually changes. It does not modify the
frozen engine and it does not change any threshold.

Usage:
    python diagnose_overflow_budget.py <style_dir> [budget_seconds]
"""
from __future__ import annotations

import json
import sys
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
LOCKED = REPO / "development" / "records" / "G0-FIVE-JUNCTIONS"
WHEEL = REPO / "recovery" / "0.8.6" / "natural_stone_studio-0.8.6.dev0-py3-none-any.whl"
for _path in (str(WHEEL), str(LOCKED), str(LOCKED.parent / "AB-VISUAL-RESTORE"),
              str(LOCKED.parent / "G0-LIVE-REGION")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import split_overflow  # noqa: E402
from shapely.geometry import LineString  # noqa: E402
from shapely.ops import polygonize_full  # noqa: E402


def rebuild_stones(edges: list[dict]) -> dict[int, object]:
    owners = defaultdict(list)
    for index, edge in enumerate(edges):
        for owner in edge["owners"]:
            owners[owner].append(index)
    stones = {}
    for owner, indices in owners.items():
        lines = [LineString(edges[index]["points"]) for index in indices]
        polygons, _, _, _ = polygonize_full(lines)
        if len(polygons.geoms) == 1:
            stones[owner] = polygons.geoms[0]
    return stones


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: diagnose_overflow_budget.py <style_dir> [budget_seconds]",
              file=sys.stderr)
        return 64
    style_dir = Path(sys.argv[1]).resolve()
    budget = float(sys.argv[2]) if len(sys.argv) > 2 else 900.0

    geometry = json.loads((style_dir / "geometry.json").read_text(encoding="utf-8"))
    edges = geometry["edges"]
    unit = None
    report_path = style_dir / "report.json"
    if report_path.is_file():
        unit = json.loads(report_path.read_text(encoding="utf-8")).get("unit")

    before = rebuild_stones(edges)
    over = []
    for owner, face in before.items():
        measured = split_overflow.measure(face)
        if measured["edges"] > split_overflow.MAX_EDGES:
            over.append((owner, measured["edges"]))
    print("stones:", len(before), "over 8 edges before:", len(over), over[:8])

    start = time.monotonic()
    new_edges, report = split_overflow.split_overflow_stones(
        edges, budget=budget, unit=unit)
    elapsed = time.monotonic() - start

    after = rebuild_stones(new_edges)
    still = []
    for owner, face in after.items():
        measured = split_overflow.measure(face)
        if measured["edges"] > split_overflow.MAX_EDGES:
            still.append((owner, measured["edges"]))

    print("budget seconds:", budget, "elapsed: %.1fs" % elapsed)
    print("split report entries:", len(report))
    for item in report[:12]:
        print("  ", json.dumps(item, ensure_ascii=False)[:220])
    print("over 8 edges after:", len(still), still[:8])
    print("stone count:", len(before), "->", len(after))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
