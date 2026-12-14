"""Style identity metrics, measured the same way the accepted review measured them.

Task NSS-NATURAL-SEAM-QUALITY-001 (Natural Stone Studio).

The four numbers are the ones the accepted five style review already used:
the median adjacent area ratio, the P90/P10 stone area spread, the bow depth
against the chord (弯深弦长比) and the share of seams that bend to both sides
(反向弯折比例).  They are the check that the public curvature rule did not
turn the five styles into one style.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np


def stats(data):
    area = np.array([p["area_mm2"] for p in data["stones"]])
    return float(np.quantile(area, .9) / np.quantile(area, .1))


def measure(paths, data):
    profiles = []
    angles = []
    for line, edge in zip(paths, data["edges"]):
        if len(edge["owners"]) != 2:
            continue
        q = np.array(line.coords)
        d = q[-1] - q[0]
        angles.append(np.arctan2(abs(d[1]), abs(d[0])))
        h = (q - q[0]) @ np.array([-d[1], d[0]]) / (d @ d)
        profiles.append([max(abs(h)), float(min(h) < -.01 and max(h) > .01)])
    if not profiles:
        return dict(sag=0.0, opposing=0.0, angle=0.0)
    table = np.array(profiles)
    return dict(sag=float(np.median(table[:, 0])),
                opposing=float(np.mean(table[:, 1])),
                angle=float(np.median(angles)))


def metrics_for(folder):
    """The four style identity numbers of one generated field."""
    from field_sample import inspect, read
    folder = Path(folder)
    data = json.loads((folder / "geometry.json").read_bytes())
    paths = read(folder, data)
    graded = inspect(data, paths)
    return dict(ratio=graded["median_adjacent_ratio"], spread=stats(graded), **measure(paths, data))


def original_reference(style, profiles=None):
    """The same four numbers taken from the registered original intent image."""
    profiles = profiles or json.loads(
        (Path(__file__).resolve().parent.parent / "G0-FIVE-JUNCTIONS" / "profiles.json").read_bytes())
    profile = profiles[style]
    q = profile["area_quantiles"]
    return dict(ratio=profile["median_adjacent_ratio"], spread=q[18] / q[2],
                sag=profile["sag_quantiles"][10], opposing=profile["both_sides"])


def compare(before, after, reference=None):
    """A compact before / after / original comparison of one style."""
    rows = []
    for key in ("ratio", "spread", "sag", "opposing"):
        row = dict(metric=key, before=before.get(key), after=after.get(key))
        if reference:
            row["original"] = reference.get(key)
        rows.append(row)
    return rows
