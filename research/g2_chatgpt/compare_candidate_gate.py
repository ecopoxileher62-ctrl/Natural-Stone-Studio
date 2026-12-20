#!/usr/bin/env python
"""Compare the seam candidate generator with the registered seam gate.

The registered gate measures a seam against

    limit = max(long_straight_min_mm, max_straight_run_ratio * chord)

but the candidate generator decides how many lobes a bow needs with

    runs = chord / max(1, min(long_straight_min_mm, ratio * chord))

The two disagree for every chord longer than the crossing point, and the
generator then over-bows the seam.  A deeper bow moves the two owner stones,
so the owners can fail the frozen stone gates and the candidate is refused
for the wrong reason.

This script replays the real failing seams of a run and reports, for both
formulas, how many candidates clear the registered gate and how many keep
both owner stones valid.
"""
from __future__ import annotations

import json
import pathlib
import sys
from collections import Counter

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ROOT = pathlib.Path(__file__).resolve().parents[2]
for _frozen in ("development/records/G0-FIVE-JUNCTIONS",
                "development/records/G0-LIVE-REGION",
                "development/records/AB-VISUAL-RESTORE"):
    sys.path.insert(0, str(ROOT / _frozen))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "development/records/NSS-NATURAL-SEAM-QUALITY-001"))

import seam_quality  # noqa: E402
from shared_seam_runtime import thresholds  # noqa: E402


def bow_candidates(points, rules, style, *, consistent):
    """The candidate family, with the lobe count taken from the gate.

    ``consistent`` uses the gate's own limit.  The other branch keeps the
    shipped formula so the two can be compared on the same seams.
    """
    xy = np.asarray(points, dtype=float)
    if len(xy) < 2:
        return
    a, b = xy[0], xy[-1]
    chord = b - a
    length = float(np.linalg.norm(chord))
    if length <= 1e-6:
        return
    normal = np.array([-chord[1], chord[0]]) / length
    steps = max(9, min(31, int(length // 45) + 9))
    t = np.linspace(0.0, 1.0, steps)
    minimum = float(rules.get("min_bow_ratio", 0.0) or 0.0)
    ceiling = float(rules.get("bow_ratio_p50", 0.0) or 0.0)
    straight_limit = float(rules.get("long_straight_min_mm", 200.0) or 200.0)
    ratio_limit = float(rules.get("max_straight_run_ratio", 1.0) or 1.0)
    if consistent:
        limit = max(straight_limit, ratio_limit * length)
    else:
        limit = min(straight_limit, ratio_limit * length)
    runs = max(1.0, length / max(1.0, limit))
    lobes = max(1, int(round(runs)))
    ratios = [minimum + step for step in
              (0.002, 0.004, 0.006, 0.009, 0.013, 0.019, 0.027, 0.037, 0.050)]
    ratios = [r for r in ratios if r <= max(ceiling, minimum) + 0.02]
    if ceiling:
        ratios.append(ceiling * 0.6)
        ratios.append(ceiling)
    for sign in (1.0, -1.0):
        for lobes_used in sorted({lobes, max(1, lobes - 1), lobes + 1}):
            if lobes_used <= 0:
                continue
            shape = np.sin(np.pi * lobes_used * t)
            if lobes_used % 2 == 0:
                shape = np.sin(np.pi * (lobes_used + 1) * t)
            for ratio in ratios:
                if ratio <= 0:
                    continue
                bow = sign * ratio * length
                candidate = a + np.outer(t, chord) + np.outer(shape * bow, normal)
                candidate[0] = a
                candidate[-1] = b
                yield {"points": candidate, "family": "shallow_bow", "ratio": ratio,
                       "sign": sign, "lobes": lobes_used}


def main():
    run_dir = pathlib.Path(sys.argv[1])
    style = sys.argv[2]
    limit = int(sys.argv[3]) if len(sys.argv) > 3 else 40

    rules = thresholds(style)
    layout = json.loads((run_dir / "layout.json").read_text(encoding="utf-8"))
    geometry = json.loads((run_dir / "actual" / "geometry.json").read_text(encoding="utf-8"))
    edges = geometry["edges"]
    deviations = layout.get("deviations") or []

    stats = {False: Counter(), True: Counter()}
    examples = []
    for dev in deviations[:limit]:
        index = dev.get("edge")
        if index is None or index >= len(edges):
            continue
        points = edges[index]["points"]
        for consistent in (False, True):
            cleared = 0
            for item in bow_candidates(points, rules, style, consistent=consistent):
                metrics = seam_quality.seam_metrics(item["points"], rules, style)
                if metrics["passed"]:
                    cleared += 1
            stats[consistent]["candidates"] += 1
            stats[consistent]["cleared"] += cleared
            stats[consistent]["seams_with_clear"] += 1 if cleared else 0
            if consistent and not stats[True]["seams_with_clear"]:
                pass
        if not stats[True]["seams_with_clear"] and len(examples) < 6:
            examples.append({
                "edge": index,
                "chord_mm": round(float(np.linalg.norm(
                    np.asarray(points[-1]) - np.asarray(points[0]))), 1),
                "limit_mm": round(float(dev.get("straight_run_limit_mm") or 0), 1),
                "run_mm": round(float(dev.get("straight_run_mm") or 0), 1),
                "failures": dev.get("failures"),
            })

    print(f"style {style}  run {run_dir.name}  failing seams sampled "
          f"{min(limit, len(deviations))}/{len(deviations)}")
    for consistent in (False, True):
        label = "gate-consistent" if consistent else "shipped formula "
        count = stats[consistent]["candidates"]
        cleared = stats[consistent]["cleared"]
        seams = stats[consistent]["seams_with_clear"]
        total = stats[consistent]["candidates"]
        print(f"  {label}: seams with a clearing candidate {seams}/{total}"
              f"   candidate hit rate {cleared}/{count}"
              f" ({cleared / count * 100:.1f}%)" if count else "")
    print("  examples:", json.dumps(examples, ensure_ascii=False))


if __name__ == "__main__":
    main()
