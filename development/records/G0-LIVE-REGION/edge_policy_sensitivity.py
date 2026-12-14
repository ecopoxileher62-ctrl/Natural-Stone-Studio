"""Sensitivity of the edge count to the semantic merge policy.

The geometry contract requires the engine to expose the semantic edge
angle threshold and merge window as named values, to record the values that
were actually in force and to test their sensitivity. The historical pair
of 0.15 degrees and 140 mm is treated here as a candidate policy, not as an
approved constant.

This script runs the fixed samples with several candidate policies and
reports how many stones and how many faces change their verdict. It changes
nothing in the repository: the policy is applied to the stored geometry for
the measurement only.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from shapely.geometry import LineString
from shapely.ops import polygonize_full

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "G0-LIVE-REGION"))
sys.path.insert(0, str(ROOT / "AB-VISUAL-RESTORE"))
sys.path.insert(0, str(ROOT / "G0-FIVE-JUNCTIONS"))
sys.path.insert(0, str(ROOT / "G0-BOUNDARY-PROTOTYPE"))

from five import audit  # noqa: E402  -- bootstraps the locked source first
from field_limits import stone  # noqa: E402

WORK = ROOT / "G0-CURVE-SUPPORT" / "work"

# Candidate policies: (merge window in mm, minimum turn in degrees).
POLICIES = [
    (140.0, 0.15),
    (140.0, 0.10),
    (140.0, 0.20),
    (120.0, 0.15),
    (160.0, 0.15),
    (100.0, 0.15),
]


def load_case(case_dir):
    data = json.loads((case_dir / "geometry.json").read_bytes())
    groups = {}
    for e in data["edges"]:
        for o in e["owners"]:
            groups.setdefault(o, []).append(LineString(e["points"]))
    return data, groups


def counts_with_policy(groups, window, turn):
    """Edge counts under a candidate policy, measured on the stored geometry."""
    import natural_stone_studio.core.semantic_geometry as geometry
    from ring_edges import ring_groups

    original = (geometry.DEFAULT_MERGE_WINDOW_MM, geometry.DEFAULT_MIN_TURN_DEG)
    geometry.DEFAULT_MERGE_WINDOW_MM = window
    geometry.DEFAULT_MIN_TURN_DEG = turn
    try:
        out = {}
        for sid, lines in groups.items():
            polys, _, _, _ = polygonize_full(lines)
            if len(polys.geoms) != 1:
                out[sid] = None
                continue
            face = polys.geoms[0]
            try:
                out[sid] = len(ring_groups(face))
            except Exception:
                out[sid] = None
        return out
    finally:
        geometry.DEFAULT_MERGE_WINDOW_MM, geometry.DEFAULT_MIN_TURN_DEG = original


def main():
    cases = []
    for name in ("arc", "bulge", "hole", "spline"):
        path = WORK / "corrected" / name / "geometry.json"
        if path.exists():
            cases.append((name, path.parent))
    # The geometry written by the joint selection stage, when it is present,
    # is measured as well so the policy sensitivity of the solved layout is
    # on record next to the one of the original layout.
    solved = HERE / "solved"
    if solved.exists():
        for name in ("arc", "bulge", "hole", "spline"):
            path = solved / name / "geometry.json"
            if path.exists():
                cases.append((name + "_solved", path.parent))
    if not cases:
        print("no stored geometry found")
        return
    report = {"note": "candidate policies, measured on the stored geometry only",
              "candidates": [], "cases": {}}
    for window, turn in POLICIES:
        entry = {"merge_window_mm": window, "min_turn_deg": turn, "cases": {}}
        for name, case_dir in cases:
            data, groups = load_case(case_dir)
            counts = counts_with_policy(groups, window, turn)
            values = [v for v in counts.values() if v is not None]
            over = sorted(sid for sid, v in counts.items()
                          if v is not None and v > 8)
            entry["cases"][name] = {
                "stones": len(counts),
                "over_eight": over,
                "over_eight_count": len(over),
                "max_edges": max(values) if values else None,
                "histogram": dict(sorted(Counter(values).items())),
            }
        report["candidates"].append(entry)
        print("policy window=%.0f turn=%.2f -> %s" % (
            window, turn,
            {k: v["over_eight_count"] for k, v in entry["cases"].items()}))
    (HERE / "edge_policy_sensitivity.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
