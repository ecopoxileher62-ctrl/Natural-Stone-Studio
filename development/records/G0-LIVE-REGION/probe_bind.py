"""Locate the boundary edges that fail to bind to a source curve.

`bind` maps every boundary edge of the partition back to the immutable
source curve. It refuses to guess: an edge that is not on the source, or
that collapses to a point, raises. This probe reports the offending edges
with the measured deviation, so the cause is a number rather than an
exception message.

Usage:
    py -3.12 probe_bind.py <fixture.dxf> <seed> [stones]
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
from regions import ALIGNED, EPS, partition  # noqa: E402
from slide import optimize  # noqa: E402

SUPPORT = HERE.parent / "G0-CURVE-SUPPORT"
PROFILES = HERE.parent / "G0-FIVE-JUNCTIONS" / "profiles.json"
NET = [1170.0, 570.0]


def main() -> int:
    fixture = Path(sys.argv[1])
    seed = int(sys.argv[2])
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 38
    doc = ezdxf.readfile(fixture)
    curves = collect(doc.modelspace())
    original, segments = outline(curves)
    origin = np.array(original.bounds[:2])
    domain = translate(original, *-origin)
    w, h = domain.bounds[2:]
    profile = json.loads(PROFILES.read_bytes())["A"]
    pts, adj, areas, unit, route = partition(domain, n, seed, profile, 10 ** 12)
    pts = optimize(pts, adj, w, h, n, unit, areas / unit ** 2, ALIGNED, NET, domain)

    bad = []
    for edge, owners in adj.items():
        if len(owners) != 1:
            continue
        pair = pts[list(edge)] + origin
        options = []
        for x, y, i, a, b in segments:
            d = y - x
            f = np.clip((pair - x) @ d / (d @ d), 0, 1)
            err = np.linalg.norm(pair - x - np.outer(f, d), axis=1).max()
            options.append((err, i, *(a + (b - a) * f)))
        error, i, t0, t1 = min(options)
        length = float(np.linalg.norm(pair[0] - pair[1]))
        if error > EPS or abs(t0 - t1) < 1.e-13:
            bad.append(dict(
                edge=[int(v) for v in edge],
                segment=int(i),
                error_mm=float(error),
                length_mm=round(length, 6),
                t0=float(t0), t1=float(t1),
                collapsed=bool(abs(t0 - t1) < 1.e-13),
                off_source=bool(error > EPS),
            ))
    print(f"fixture={fixture.name} seed={seed} n={n} route={route} EPS={EPS}")
    print(f"boundary edges failing to bind: {len(bad)}")
    for row in bad:
        print("   ", json.dumps(row, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
