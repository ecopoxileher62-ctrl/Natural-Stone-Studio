"""Summarise a matrix of runs against the registered gate.

Every case is measured with the registered seam thresholds, so the numbers
are comparable with the accepted G0 layout of the same style and stock.
The gate is the acceptance criterion and it is used as it stands.
"""
from __future__ import annotations

import collections
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "development/records/NSS-NATURAL-SEAM-QUALITY-001"))
sys.path.insert(0, str(ROOT / "research/g2_chatgpt"))

import numpy as np  # noqa: E402

import seam_quality  # noqa: E402

CATALOG = seam_quality.load_thresholds(
    ROOT / "development/records/NSS-NATURAL-SEAM-QUALITY-001" / "thresholds.json")


def measure(tag: str, style: str):
    """The registered-gate result of one run."""
    run = ROOT / "runs" / tag
    geometry = json.loads((run / "actual" / "geometry.json").read_text(encoding="utf-8"))
    internal = [edge for edge in geometry["edges"]
                if len(edge["owners"]) == 2 and not edge.get("source_interval")]
    rules = seam_quality.style_thresholds(CATALOG, style)
    failures = collections.Counter()
    bad = 0
    bows = []
    for edge in internal:
        metrics = seam_quality.seam_metrics(edge["points"], rules, style)
        bows.append(metrics["bow"]["bow_ratio"])
        if not metrics["passed"]:
            bad += 1
            for name in metrics["failures"]:
                failures[name] += 1
    straight = sum(1 for edge in internal if len(edge["points"]) == 2)
    return dict(stones=geometry["stones"], seams=len(internal), straight=straight,
                bad=bad, failures=dict(failures),
                bow=float(np.percentile(bows, 50)))


def main() -> None:
    prefixes = sys.argv[1:] or ["GX"]
    for prefix in prefixes:
        print(f"== {prefix}: registered gate, 120.00 m2, seed 43")
        print(f"   {'style':4}{'stock':9}{'pcs':>5}{'seams':>7}{'straight':>9}"
              f"{'dev':>6}{'rate':>7}{'bow p50':>9}   failures")
        for style in "ABCDE":
            for stock in ("1500", "1800"):
                tag = f"{prefix}_{style}_{stock}"
                if not (ROOT / "runs" / tag / "actual" / "geometry.json").exists():
                    continue
                row = measure(tag, style)
                print(f"   {style:4}{stock:9}{row['stones']:5}{row['seams']:7}"
                      f"{row['straight']:9}{row['bad']:6}"
                      f"{row['bad'] * 100 // row['seams']:6}%{row['bow']:9.4f}   {row['failures']}")


if __name__ == "__main__":
    main()
