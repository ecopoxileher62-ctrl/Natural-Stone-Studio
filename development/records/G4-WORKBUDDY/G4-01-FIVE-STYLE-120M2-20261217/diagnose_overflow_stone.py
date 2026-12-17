"""Why the frozen split cannot cut the 120 m2 nine-edge stones.

For one overflowing stone the script walks the same candidate cut positions
the frozen ``_try_splits`` uses and records, for every position, which gate
rejected it:

* the split did not produce two polygons;
* one half failed the edge / width / stock / validity gate set;
* the cut points were not clear of the existing junctions;
* the rebuilt layout failed the whole junction audit.

No threshold is changed and the frozen engine is not modified. The result
tells the core owner whether the nine-edge stone is a budget problem, a
clearance problem or a genuinely unsplittable shape.

Usage:
    python diagnose_overflow_stone.py <style_dir> <stone_index>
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

import numpy as np  # noqa: E402
import split_overflow  # noqa: E402
from shapely.geometry import LineString  # noqa: E402
from shapely.ops import polygonize_full, split  # noqa: E402


def main() -> int:
    if len(sys.argv) < 3:
        print("usage: diagnose_overflow_stone.py <style_dir> <stone_index>",
              file=sys.stderr)
        return 64
    style_dir = Path(sys.argv[1]).resolve()
    target = int(sys.argv[2])

    geometry = json.loads((style_dir / "geometry.json").read_text(encoding="utf-8"))
    edges = geometry["edges"]
    report = json.loads((style_dir / "report.json").read_text(encoding="utf-8"))
    unit = report.get("unit")

    owners = defaultdict(list)
    for index, edge in enumerate(edges):
        for owner in edge["owners"]:
            owners[owner].append(index)
    own = [LineString(edges[index]["points"]) for index in owners[target]]
    polygons, _, _, _ = polygonize_full(own)
    face = polygons.geoms[0]
    measured = split_overflow.measure(face)
    print("stone", target, "edges", measured["edges"], "width",
          round(measured["width"], 1), "area", round(face.area))
    print("bounds", [round(v, 1) for v in face.bounds])

    junctions, _ = split_overflow._junction_points(edges, unit)
    minx, miny, maxx, maxy = face.bounds
    width, height = maxx - minx, maxy - miny
    along = "x" if width >= height else "y"
    span = max(width, height)

    rejected = defaultdict(int)
    samples = []
    for frac in np.linspace(0.30, 0.70, 401):
        if along == "x":
            cut = minx + span * frac
            cutter = LineString([(cut, miny - 200.0), (cut, maxy + 200.0)])
        else:
            cut = miny + span * frac
            cutter = LineString([(minx - 200.0, cut), (maxx + 200.0, cut)])
        try:
            parts = split(face, cutter)
        except Exception:
            rejected["split_failed"] += 1
            continue
        if len(parts.geoms) != 2:
            rejected["not_two_parts"] += 1
            continue
        halves = sorted(parts.geoms, key=lambda p: -p.area)
        left = split_overflow.measure(halves[0])
        right = split_overflow.measure(halves[1])
        if not (split_overflow.acceptable(left) and split_overflow.acceptable(right)):
            rejected["half_not_acceptable"] += 1
            if len(samples) < 6:
                samples.append({
                    "frac": round(float(frac), 4),
                    "left_edges": left["edges"], "left_width": round(left["width"], 1),
                    "left_stock": left["stock"], "left_valid": left["valid"],
                    "right_edges": right["edges"], "right_width": round(right["width"], 1),
                    "right_stock": right["stock"], "right_valid": right["valid"],
                })
            continue
        points = split_overflow._cut_points(face, cutter)
        if len(points) != 2:
            rejected["cut_points"] += 1
            continue
        if not all(split_overflow._clear_of_junctions(p.coords[0], junctions, unit)
                   for p in points):
            rejected["junction_clearance"] += 1
            continue
        trial = split_overflow._build_split(edges, face, cutter, halves, target,
                                            999999, 999998)
        if trial is None:
            rejected["build_failed"] += 1
            continue
        if not split_overflow._layout_is_clean(trial, unit):
            rejected["layout_not_clean"] += 1
            continue
        rejected["ACCEPTED"] += 1

    print("rejection histogram:", dict(rejected))
    print("sample half measurements:")
    for item in samples:
        print("  ", json.dumps(item, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
