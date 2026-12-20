"""Measure the registered gate against the scaled one on the same geometry.

The seam rule reads its straight-run limit as the larger of an absolute
floor and a share of the seam, so raising the floor raises the limit and
lets the same seam through.  The corner rule clusters the convex turns
that lie within one merge window, so a wider window merges more of them
and reports fewer corners.

This measures both on one geometry, so the effect of the scale on the
gate is visible without changing the geometry.
"""
from __future__ import annotations

import collections
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
for extra in ("development/records/NSS-NATURAL-SEAM-QUALITY-001",
              "research/g2_chatgpt"):
    sys.path.insert(0, str(ROOT / extra))

import seam_quality  # noqa: E402
from shared_seam_runtime import thresholds  # noqa: E402


def main() -> None:
    style = sys.argv[1] if len(sys.argv) > 1 else "B"
    tags = sys.argv[2:] or ["M_B_1800"]
    for tag in tags:
        path = ROOT / "runs" / tag / "actual" / "geometry.json"
        if not path.exists():
            print("no run", tag)
            continue
        geometry = json.loads(path.read_text(encoding="utf-8"))
        internal = [edge for edge in geometry["edges"]
                    if len(edge["owners"]) == 2 and not edge.get("source_interval")]
        print(f"== {tag}: {len(internal)} internal seams")
        for label, factor in (("registered (factor 1)", 1.0),
                              ("scaled   (factor 1.93)", 1.93)):
            rules = thresholds(style, factor)
            failures = collections.Counter()
            bad = 0
            for edge in internal:
                metrics = seam_quality.seam_metrics(edge["points"], rules, style)
                if not metrics["passed"]:
                    bad += 1
                    for name in metrics["failures"]:
                        failures[name] += 1
            print(f"   {label}: {bad:4d} ({bad * 100 // len(internal):2d}%)  "
                  f"{dict(failures)}")


if __name__ == "__main__":
    main()
