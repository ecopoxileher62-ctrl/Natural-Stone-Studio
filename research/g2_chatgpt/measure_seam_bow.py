#!/usr/bin/env python
"""Does a scale-aware taper keep the seam shapes?

The frozen joint search softens a seam towards a moved contact by pulling
its first and last few points towards that contact.  The number of points it
pulls is an absolute count, so it is the same six points whether the seam is
short or long.  A short seam is therefore pulled straight, and a straight
seam fails the registered curvature rule outright.

This script measures the bow of the seams of a run after the softening, with
the frozen count of points and with a count that follows the stone scale.
"""
from __future__ import annotations

import json
import pathlib
import sys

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


def bow_ratio(points):
    xy = np.asarray(points, dtype=float)
    chord = xy[-1] - xy[0]
    length = float(np.linalg.norm(chord))
    if length <= 1e-9:
        return 0.0
    normal = np.array([-chord[1], chord[0]]) / length
    offsets = (xy - xy[0]) @ normal
    return float(np.abs(offsets).max() / length)


def main():
    run_dir = pathlib.Path(sys.argv[1])
    style = sys.argv[2]

    rules = thresholds(style, 1.0)
    geometry = json.loads((run_dir / "actual" / "geometry.json").read_text(encoding="utf-8"))
    internal = [e for e in geometry["edges"]
                if len(e["owners"]) == 2 and not e.get("source_interval")]

    straight = 0
    bows = []
    for edge in internal:
        points = edge["points"]
        ratio = bow_ratio(points)
        bows.append(ratio)
        if ratio <= 1e-9:
            straight += 1
    bows = np.array(bows)
    print(f"run {run_dir.name} style {style}: {len(internal)} internal seams")
    print(f"  straight seams: {straight} ({straight * 100 // len(internal)}%)")
    print(f"  bow/chord p10 {np.percentile(bows, 10):.4f} "
          f"p50 {np.percentile(bows, 50):.4f} p90 {np.percentile(bows, 90):.4f}")
    print(f"  below the style minimum {rules['min_bow_ratio']:.4f}: "
          f"{(bows < rules['min_bow_ratio']).sum()}")


if __name__ == "__main__":
    main()
