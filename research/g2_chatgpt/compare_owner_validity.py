#!/usr/bin/env python
"""Which bow shape keeps both owner stones valid?

The frozen stone gate allows a stone 5 to 8 effective edges, and at the
larger stock sizes almost every stone already uses all 8.  A seam repair is
therefore only allowed to add a bend that the owner can absorb without
growing a new semantic corner.

The semantic corner rule counts convex turn groups, and a group becomes a
corner only when its accumulated turn reaches the threshold.  A sine wave
concentrates its curvature at its crests, so a crest window can pass the
threshold on its own and add a corner.  A circular arc spreads the same
total turn evenly, so it stays below the threshold in every window.

This script replays the real failing seams of a run and reports, for every
candidate shape, how many candidates clear the registered seam gate and how
many keep both owner stones valid.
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

import seam_quality  # noqa: E402
from shared_seam_runtime import thresholds, _owner_violations  # noqa: E402


def arc_points(a, b, normal, ratio, points):
    """A circular bulge from a to b with the given sagitta ratio."""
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
    candidate = centre + np.column_stack(
        (np.cos(angles) * radius, np.sin(angles) * radius))
    candidate[0] = a
    candidate[-1] = b
    return candidate


def wave_points(a, b, normal, ratio, lobes, points):
    """The shipped sine wave, for comparison."""
    chord = b - a
    length = float(np.linalg.norm(chord))
    t = np.linspace(0.0, 1.0, points)
    shape = np.sin(np.pi * lobes * t)
    if lobes % 2 == 0:
        shape = np.sin(np.pi * (lobes + 1) * t)
    bow = ratio * length
    candidate = a + np.outer(t, chord) + np.outer(shape * bow, normal)
    candidate[0] = a
    candidate[-1] = b
    return candidate


def candidates(seam_points, rules, style, kind):
    xy = np.asarray(seam_points, dtype=float)
    if len(xy) < 2:
        return
    a, b = xy[0], xy[-1]
    chord = b - a
    length = float(np.linalg.norm(chord))
    if length <= 1e-6:
        return
    normal = np.array([-chord[1], chord[0]]) / length
    minimum = float(rules.get("min_bow_ratio", 0.0) or 0.0)
    ceiling = float(rules.get("bow_ratio_p50", 0.0) or 0.0)
    straight_limit = float(rules.get("long_straight_min_mm", 200.0) or 200.0)
    ratio_limit = float(rules.get("max_straight_run_ratio", 1.0) or 1.0)
    limit = max(straight_limit, ratio_limit * length)
    lobes = max(1, int(round(length / max(1.0, limit))))
    ratios = [minimum + step for step in
              (0.0005, 0.001, 0.002, 0.004, 0.006, 0.009, 0.013, 0.019,
               0.027, 0.037, 0.050)]
    ratios = [r for r in ratios if r <= max(ceiling, minimum) + 0.02]
    if ceiling:
        ratios.extend([ceiling * 0.6, ceiling])
    for sign in (1.0, -1.0):
        for ratio in ratios:
            if kind == "arc":
                for count in (7, 13, 25, 41, 65):
                    candidate = arc_points(a, b, normal * sign, ratio, count)
                    if candidate is not None:
                        yield {"points": candidate, "kind": kind, "ratio": ratio,
                               "sign": sign, "count": count}
            else:
                for count in (13, 25, 41):
                    candidate = wave_points(a, b, normal * sign, ratio, lobes, count)
                    yield {"points": candidate, "kind": kind, "ratio": ratio,
                           "sign": sign, "count": count, "lobes": lobes}


def main():
    run_dir = pathlib.Path(sys.argv[1])
    style = sys.argv[2]
    sample = int(sys.argv[3]) if len(sys.argv) > 3 else 30

    rules = thresholds(style)
    layout = json.loads((run_dir / "layout.json").read_text(encoding="utf-8"))
    geometry = json.loads((run_dir / "actual" / "geometry.json").read_text(encoding="utf-8"))
    edges = geometry["edges"]
    deviations = layout.get("deviations") or []
    limits = json.loads((run_dir / "limits.json").read_text(encoding="utf-8"))
    net = (float(limits.get("maximum_length_mm") or 0.0),
           float(limits.get("maximum_width_mm") or 0.0))

    lines = [LineString(e["points"]) for e in edges]
    incident = {}
    for index, edge in enumerate(edges):
        for owner in edge["owners"]:
            incident.setdefault(owner, []).append(index)

    kinds = ("arc", "wave")
    stats = {kind: Counter() for kind in kinds}
    best_by_kind = {kind: Counter() for kind in kinds}

    for dev in deviations[:sample]:
        index = dev.get("edge")
        if index is None or index >= len(edges):
            continue
        original = edges[index]["points"]
        owners = edges[index]["owners"]
        for kind in kinds:
            for item in candidates(original, rules, style, kind):
                candidate = np.array(item["points"], dtype=float, copy=True)
                if candidate.ndim != 2 or len(candidate) < 2:
                    continue
                candidate[0], candidate[-1] = original[0], original[-1]
                if not seam_quality.seam_metrics(candidate, rules, style)["passed"]:
                    continue
                stats[kind]["cleared"] += 1
                previous = lines[index]
                lines[index] = LineString(candidate)
                violations = []
                for owner in owners:
                    violations.extend(_owner_violations(lines, incident, owner, limits, net))
                lines[index] = previous
                if not violations:
                    stats[kind]["valid"] += 1
                    key = f"ratio={item['ratio']:.4f} sign={int(item['sign'])} n={item['count']}"
                    best_by_kind[kind][key] += 1
        for kind in kinds:
            stats[kind]["seams"] += 1

    print(f"style {style}  run {run_dir.name}  failing seams sampled "
          f"{min(sample, len(deviations))}/{len(deviations)}")
    for kind in kinds:
        s = stats[kind]
        print(f"  {kind:5}: gate-clearing candidates {s['cleared']}"
              f"   owner-valid {s['valid']}")
        if best_by_kind[kind]:
            print("        best settings:", best_by_kind[kind].most_common(4))


if __name__ == "__main__":
    main()
