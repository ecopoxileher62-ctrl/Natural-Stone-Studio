"""Calibrate the public seam-curvature thresholds from the original intent images.

Task NSS-NATURAL-SEAM-QUALITY-001.

The five registered original intent images are the only source for the style
dependent numbers.  They carry no physical scale, so every measured quantity is
scale free: the bow depth of a seam is measured against its own chord, and the
visually straight run is measured against its own chord as well.  The millimetre
thresholds come from the existing V2.0 product constants, not from this file.

The result is written as ``thresholds.json`` next to this module and is read by
``seam_quality.py`` and ``seam_curvature.py``.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
FIVE = HERE.parent / "G0-FIVE-JUNCTIONS"
import sys
sys.path.insert(0, str(FIVE))
from fit import source  # noqa: E402  (identity check against the registered register)

STYLES = "ABCDE"
CST = timezone(timedelta(hours=8))


def _pairs(path):
    """Boundary pixel sets of every stone pair in one original intent image."""
    gray = np.asarray(Image.open(path).convert("L"))
    labels, _ = ndimage.label(gray > 140)
    areas = np.bincount(labels.ravel())
    labels[areas[labels] < gray.size * .0005] = 0
    closest = ndimage.distance_transform_edt(labels == 0, return_indices=True, return_distances=False)
    ids = labels[tuple(closest)]
    border = set(np.r_[ids[0], ids[-1], ids[:, 0], ids[:, -1]])
    samples = {}
    for axis in (0, 1):
        yy, xx = np.where(np.diff(ids, axis=axis) != 0)
        for y, x in zip(yy.tolist(), xx.tolist()):
            a, b = sorted((int(ids[y, x]), int(ids[y + 1 - axis, x + axis])))
            if a not in border and b not in border:
                samples.setdefault((a, b), []).append((x + .5 * axis, y + .5 * (1 - axis)))
    return samples, ids, border


def _straight_fraction(points):
    """Longest visually straight run of a polyline, as a share of its length."""
    p = np.asarray(points, dtype=float)
    if len(p) < 3:
        return 1.0
    seg = np.diff(p, axis=0)
    lengths = np.linalg.norm(seg, axis=1)
    keep = lengths > 0
    seg = seg[keep]
    lengths = lengths[keep]
    if len(lengths) == 0:
        return 1.0
    total = float(lengths.sum())
    drift_tol = 0.01 * total
    best = 0.0
    run = 0.0
    direction = None
    reference = None
    for k in range(len(lengths)):
        unit = seg[k] / lengths[k]
        if direction is None:
            direction = unit
            reference = p[k]
            run = float(lengths[k])
        else:
            cos = float(np.clip(direction @ unit, -1.0, 1.0))
            turn = np.degrees(np.arccos(cos))
            drift = abs(float(np.cross(p[k + 1] - reference, direction)))
            if turn <= 0.75 and drift <= drift_tol:
                run += float(lengths[k])
            else:
                direction = unit
                reference = p[k]
                run = float(lengths[k])
        best = max(best, run)
    return best / total if total > 0 else 1.0


def measure_style(key):
    path, digest = source(key)
    samples, ids, border = _pairs(path)
    bows = []
    fractions = []
    straight = 0
    used = 0
    for pair, points in samples.items():
        if len(points) < 20:
            continue
        pts = np.asarray(points, dtype=float)
        axis = np.linalg.eigh(np.cov(pts.T))[1][:, -1]
        u = pts @ axis
        start = pts[u.argmin()]
        v = pts[u.argmax()] - start
        length = float(np.linalg.norm(v))
        if length < 28:
            continue
        used += 1
        t = (pts - start) @ v / length ** 2
        h = (pts - start) @ np.array([-v[1], v[0]]) / length ** 2
        bow = float(np.abs(h).max())
        bows.append(bow)
        if bow < 1e-4:
            straight += 1
        fractions.append(_straight_fraction(pts))
    if not bows:
        raise ValueError(f"{key}: no usable seam samples in the original image")
    bows = np.asarray(bows)
    fractions = np.asarray(fractions)
    q = np.linspace(0, 1, 21)
    return dict(
        sha256=digest,
        original_seams=used,
        original_straight_seams=straight,
        bow_ratio_quantiles=np.quantile(bows, q).tolist(),
        straight_run_fraction_quantiles=np.quantile(fractions, q).tolist(),
        bow_ratio_p05=float(np.quantile(bows, .05)),
        bow_ratio_p50=float(np.quantile(bows, .50)),
        straight_run_fraction_p95=float(np.quantile(fractions, .95)),
        straight_run_fraction_max=float(fractions.max()),
    )


def build():
    styles = {}
    raw = {}
    for key in STYLES:
        data = measure_style(key)
        raw[key] = data
        styles[key] = dict(
            # A seam flatter than the flattest 5% of the original intent image's
            # own seams is straighter than the style's natural range.
            min_bow_ratio=round(data["bow_ratio_p05"], 6),
            # The longest visually straight run that still occurs naturally in
            # the original intent image of this style.
            max_straight_run_ratio=round(min(0.55, max(0.05, data["straight_run_fraction_p95"])), 6),
            bow_ratio_p50=round(data["bow_ratio_p50"], 6),
        )
    thresholds = dict(
        task="NSS-NATURAL-SEAM-QUALITY-001",
        generated_at=datetime.now(CST).isoformat(timespec="seconds"),
        shared=dict(
            angle_tol_deg=0.75,
            drift_tol_mm=1.0,
            long_straight_min_mm=200.0,
            max_straight_run_ratio=0.55,
            min_effective_edges=5,
            max_effective_edges=8,
            min_stone_width_mm=200.0,
            max_aspect_ratio=2.6,
        ),
        styles=styles,
        calibration=raw,
        notes=[
            "min_bow_ratio: 5th percentile of the original intent image bow/chord ratios.",
            "max_straight_run_ratio: 95th percentile of the original intent image straight-run share,",
            "  capped by the shared 0.55 rule and floored by 0.05.",
            "long_straight_min_mm: V2.0 minimum effective stone width; a straight run longer",
            "  than the narrowest allowed stone reads as a long straight line.",
            "angle_tol_deg / drift_tol_mm: visual straightness of a 1:50 plan, also below the joint width.",
        ],
    )
    out = HERE / "thresholds.json"
    out.write_text(json.dumps(thresholds, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return thresholds


if __name__ == "__main__":
    data = build()
    for key in STYLES:
        print(key, json.dumps(data["styles"][key], ensure_ascii=False),
              "original seams", data["calibration"][key]["original_seams"],
              "original straight", data["calibration"][key]["original_straight_seams"])
