#!/usr/bin/env python
"""Summarise a matrix of run_engine.py runs.

Reads every runs/<tag>/layout.json, and reports for each case the piece
count, the area CV, the small/medium/large split, the largest stone in
absolute millimetres, and the seam deviation breakdown.

Usage:
    python summarise_run_matrix.py runs/NEW_A_1500 runs/NEW_A_1800 ...
"""
from __future__ import annotations

import json
import math
import pathlib
import sys
from collections import Counter


def polygon_area_mm2(points):
    """Signed-area-free polygon area in mm^2 (shoelace)."""
    total = 0.0
    count = len(points)
    for index in range(count):
        x0, y0 = points[index]
        x1, y1 = points[(index + 1) % count]
        total += x0 * y1 - x1 * y0
    return abs(total) / 2.0


def bbox_mm(points):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return (max(xs) - min(xs), max(ys) - min(ys))


def summarise(run_dir: pathlib.Path):
    layout_path = run_dir / "layout.json"
    harness_path = run_dir / "harness.json"
    if not layout_path.exists():
        return None
    layout = json.loads(layout_path.read_text(encoding="utf-8"))
    harness = {}
    if harness_path.exists():
        harness = json.loads(harness_path.read_text(encoding="utf-8"))

    faces = layout.get("faces", [])
    deviations = layout.get("deviations", [])
    scale = layout.get("scale", {}) or {}

    areas = []
    boxes = []
    for face in faces:
        ring = face.get("ring") or []
        if len(ring) < 3:
            continue
        areas.append(polygon_area_mm2(ring))
        boxes.append(bbox_mm(ring))

    result = {
        "run": run_dir.name,
        "style": harness.get("style"),
        "stock_mm": harness.get("stock_mm"),
        "seconds": round(harness.get("seconds", 0.0), 1),
        "pieces": len(faces),
        "unit_mm": scale.get("unit_mm"),
        "reference_peak_mm": scale.get("reference_peak_mm"),
        "fit_angle_deg": scale.get("fit_angle_deg"),
        "deviations": len(deviations),
    }

    if areas:
        mean = sum(areas) / len(areas)
        var = sum((a - mean) ** 2 for a in areas) / len(areas)
        result["cv"] = round(math.sqrt(var) / mean, 4) if mean else None
        result["mean_area_mm2"] = round(mean, 1)
        result["min_area_mm2"] = round(min(areas), 1)
        result["max_area_mm2"] = round(max(areas), 1)
        # size split: third of the area range, matching the G0 grading intent
        ordered = sorted(areas)
        n = len(ordered)
        small = ordered[: n // 3]
        medium = ordered[n // 3 : 2 * n // 3]
        large = ordered[2 * n // 3 :]
        result["small_medium_large"] = [len(small), len(medium), len(large)]
        result["area_ratio_large_over_small"] = (
            round(large[-1] / small[0], 2) if small and large and small[0] else None
        )
        # the physically largest stone, with its absolute bbox
        biggest = max(range(len(areas)), key=lambda i: areas[i])
        result["largest_bbox_mm"] = [round(v, 1) for v in boxes[biggest]]
        result["largest_area_mm2"] = round(areas[biggest], 1)

    failures = Counter()
    reasons = Counter()
    straight_runs = []
    for dev in deviations:
        for failure in dev.get("failures", []) or []:
            failures[failure] += 1
        if dev.get("straight_run_mm") is not None:
            straight_runs.append(dev["straight_run_mm"])
        reason = dev.get("reason")
        if reason:
            reasons[reason.split(".")[0][:60]] += 1
    result["failure_kinds"] = dict(failures)
    result["top_reasons"] = reasons.most_common(3)
    if straight_runs:
        result["straight_run_max_mm"] = round(max(straight_runs), 1)
        result["straight_run_mean_mm"] = round(sum(straight_runs) / len(straight_runs), 1)
    return result


def main():
    targets = [pathlib.Path(p) for p in sys.argv[1:]]
    if not targets:
        targets = sorted(pathlib.Path("runs").glob("NEW_*"))
    rows = []
    for target in targets:
        summary = summarise(target)
        if summary:
            rows.append(summary)
    print(json.dumps(rows, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
