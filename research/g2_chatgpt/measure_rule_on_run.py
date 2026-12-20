#!/usr/bin/env python
"""Measure the registered seam rule on a run, with and without scaled thresholds.

The geometry is the one the run actually produced.  Only the thresholds
change, so the difference is the effect of the stone scale on the rule.
"""
from __future__ import annotations

import json
import pathlib
import sys
from collections import Counter

HERE = pathlib.Path(__file__).resolve().parent
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "development/records/NSS-NATURAL-SEAM-QUALITY-001"))

import seam_quality  # noqa: E402


def main():
    run_dir = pathlib.Path(sys.argv[1])
    style = sys.argv[2]
    factor = float(sys.argv[3])

    catalog = seam_quality.load_thresholds(
        ROOT / "development/records/NSS-NATURAL-SEAM-QUALITY-001" / "thresholds.json")
    absolute = seam_quality.style_thresholds(catalog, style)
    scaled = dict(absolute)
    for key in ("long_straight_min_mm", "min_stone_width_mm"):
        if scaled.get(key):
            scaled[key] = scaled[key] * factor

    geometry = json.loads((run_dir / "actual" / "geometry.json").read_text(encoding="utf-8"))
    internal = [e for e in geometry["edges"] if len(e["owners"]) == 2]
    two_point = [e for e in internal if len(e["points"]) == 2]

    for label, rules in (("absolute", absolute), ("scaled", scaled)):
        failures = Counter()
        passed = 0
        for edge in internal:
            metrics = seam_quality.seam_metrics(edge["points"], rules, style)
            if metrics["passed"]:
                passed += 1
            for name in metrics["failures"]:
                failures[name] += 1
        print(f"  {label:9}: {passed}/{len(internal)} seams pass "
              f"({passed * 100 // max(len(internal), 1)}%)  failures {dict(failures)}")

    # The straight seams are a separate matter: the rule can only be met by
    # bending a seam, and a seam that the generator left straight needs the
    # bending to start from nothing.
    print(f"  straight two-point seams: {len(two_point)}/{len(internal)} "
          f"({len(two_point) * 100 // max(len(internal), 1)}%)")


if __name__ == "__main__":
    main()
