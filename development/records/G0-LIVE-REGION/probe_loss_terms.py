"""Measure the real contribution of every slide.optimize loss term.

The objective in slide.optimize mixes five different penalties. This probe
recomputes each term separately, for every stone, on the real partition
output of a fixed sample, so the term responsible for a narrow stone is
identified by measurement instead of by reading the formula.

Usage:
    py -3.12 probe_loss_terms.py [fixture.dxf] [seed] [stones]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from shapely.affinity import translate

HERE = Path(__file__).resolve().parent
for extra in (HERE.parent / "G0-FIVE-JUNCTIONS",
              HERE.parent / "AB-VISUAL-RESTORE",
              HERE.parent / "G0-BOUNDARY-PROTOTYPE"):
    sys.path.insert(0, str(extra))

import ezdxf  # noqa: E402
from native import collect, outline  # noqa: E402
from regions import ALIGNED, partition  # noqa: E402
from field_balance import rings  # noqa: E402

SUPPORT = HERE.parent / "G0-CURVE-SUPPORT"
PROFILES = HERE.parent / "G0-FIVE-JUNCTIONS" / "profiles.json"
NET = [1170.0, 570.0]


def main() -> int:
    fixture = Path(sys.argv[1]) if len(sys.argv) > 1 else \
        SUPPORT / "work" / "curve-inputs" / "concave_hole.dxf"
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 43
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 38
    doc = ezdxf.readfile(fixture)
    curves = collect(doc.modelspace())
    original, _ = outline(curves)
    origin = np.array(original.bounds[:2])
    domain = translate(original, *-origin)
    w, h = domain.bounds[2:]
    profile = json.loads(PROFILES.read_bytes())["A"]
    pts, adj, areas, unit, route = partition(domain, n, seed, profile, 10 ** 12)

    clearance = ALIGNED
    base = pts / unit
    paths = rings(adj, n)
    for r in paths:
        q = base[r]
        if np.sum(q[:, 0] * np.roll(q[:, 1], -1) - q[:, 1] * np.roll(q[:, 0], -1)) < 0:
            r.reverse()
    prev, mid, nxt, face = np.array(
        [(r[k - 1], x, r[(k + 1) % len(r)], i)
         for i, r in enumerate(paths) for k, x in enumerate(r)]).T
    size = max(map(len, paths))
    ids = np.array([r + [r[0]] * (size - len(r)) for r in paths])
    a, b = np.triu_indices(len(base), 1)
    binc = np.bincount(mid, minlength=len(base))
    limits = np.where((binc[a] >= 2) & (binc[b] >= 2), clearance + .012, .22)
    angles = np.arange(72) * np.pi / 72
    axes = np.array([np.cos(angles), np.sin(angles)])
    ix = np.arange(n)

    p = base
    g = np.zeros_like(base)
    # term 1: displacement regularity
    t_disp = .5 * np.sum(g * g)
    # term 2: minimum edge length
    d = p[a] - p[b]
    le = np.maximum(1e-9, np.linalg.norm(d, axis=1))
    eps = np.minimum(0, le - limits)
    t_edge = 240 * (eps @ eps)
    short = []
    for k in np.flatnonzero(eps < 0)[:12]:
        short.append(dict(pair=(int(a[k]), int(b[k])),
                          length_mm=round(float(le[k] * unit), 2),
                          limit_mm=round(float(limits[k] * unit), 2),
                          deficit_mm=round(float(-eps[k] * unit), 2)))
    # term 3: corner angle
    l = p[prev] - p[mid]
    r = p[nxt] - p[mid]
    ll = np.maximum(np.linalg.norm(l, axis=1)[:, None], 1e-9)
    rr = np.maximum(np.linalg.norm(r, axis=1)[:, None], 1e-9)
    L, R = l / ll, r / rr
    dot = np.sum(L * R, axis=1)
    excess = np.maximum(0, dot - .22)
    t_angle = 4 * (excess @ excess)
    # term 4: width / length / thin / aspect / gap
    support = (p @ axes)[ids]
    spans = np.ptp(support, axis=1)
    narrow = np.argmin(spans, axis=1)
    across = (narrow + 36) % 72
    side = np.argmin(spans * np.roll(spans, 36, axis=1), axis=1)
    other = (side + 36) % 72
    major = np.where(spans[ix, side] > spans[ix, other], side, other)
    length = spans[ix, major]
    wide = np.maximum(0, spans[ix, narrow] - (NET[1] - 30) / unit)
    long = np.maximum(0, spans[ix, across] - (NET[0] - 35) / unit)
    area = .5 * np.bincount(face, p[mid, 0] * p[nxt, 1] - p[mid, 1] * p[nxt, 0])
    thin = np.minimum(0, area - length * 229 / unit)
    aspect = np.maximum(0, length ** 2 - 2.22 * area)
    gap = area - areas / unit ** 2
    t_wide = float(np.sum(30 * wide ** 2))
    t_long = float(np.sum(20 * long ** 2))
    t_thin = float(np.sum(25 * thin ** 2))
    t_aspect = float(np.sum(2 * aspect ** 2))
    t_gap = float(np.sum(.25 * gap ** 2))

    print(f"fixture={fixture.name} seed={seed} n={n} route={route} unit={unit:.3f}")
    print("loss terms at the partition output (before optimize):")
    for name, value in (("edge_length", t_edge), ("corner_angle", t_angle),
                        ("wide(upper)", t_wide), ("long(upper)", t_long),
                        ("thin", t_thin), ("aspect", t_aspect), ("gap", t_gap)):
        print(f"    {name:14s} {value:12.4f}")
    print(f"    short edges (up to 12): {json.dumps(short, ensure_ascii=False)}")
    narrow_rows = []
    for i in ix:
        narrow_rows.append(dict(
            id=int(i),
            narrow_span_mm=round(float(spans[i, narrow[i]] * unit), 2),
            major_span_mm=round(float(length[i] * unit), 2),
            area_mm2=round(float(area[i] * unit ** 2), 1),
            wide_term=float(30 * wide[i] ** 2),
            long_term=float(20 * long[i] ** 2),
            thin_term=float(25 * thin[i] ** 2),
            aspect_term=float(2 * aspect[i] ** 2),
            gap_term=float(.25 * gap[i] ** 2),
        ))
    narrow_rows.sort(key=lambda r: r["narrow_span_mm"])
    print("  five narrowest stones at partition:")
    for r in narrow_rows[:5]:
        print("   ", json.dumps(r, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
