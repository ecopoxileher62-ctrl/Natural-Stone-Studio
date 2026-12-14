"""Compare the partition back ends on a fixed sample.

`scaffold` uses a weighted Voronoi that only moves weights; `relax` also
moves the site positions. This probe runs both on the same seed and reports
the area distribution, the shortest edges and the narrowest stones, so the
choice of partition back end is made on measurement.

Usage:
    py -3.12 probe_partition.py [fixture.dxf] [seed] [stones]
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
from regions import extract, relax  # noqa: E402
from prototype import scaffold  # noqa: E402

SUPPORT = HERE.parent / "G0-CURVE-SUPPORT"
PROFILES = HERE.parent / "G0-FIVE-JUNCTIONS" / "profiles.json"


def describe(label, cells, domain, n, unit):
    # scaffold and relax both return cells already scaled back to millimetres.
    areas = np.array([p.area for p in cells])
    mean = domain.area / n
    print(f"--- {label} ---")
    print(f"    area min={areas.min():.0f} ({areas.min() / mean:.0%} of mean) "
          f"max={areas.max():.0f} p10={np.percentile(areas, 10):.0f} "
          f"median={np.median(areas):.0f}")
    print(f"    cells below 50% mean: {int((areas < .5 * mean).sum())}  "
          f"below 70% mean: {int((areas < .7 * mean).sum())}")
    return areas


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
    profile = json.loads(PROFILES.read_bytes())["A"]
    print(f"fixture={fixture.name} seed={seed} n={n} domain={domain.area:.0f}")

    for label, back in (("scaffold", "scaffold"), ("relax", "relax")):
        try:
            if back == "scaffold":
                cells, unit = scaffold(domain, n, seed, profile, 10 ** 12)
            else:
                cells, unit = relax(domain, n, seed, profile, 10 ** 12)
            describe(label, cells, domain, n, unit)
            pts, adj, areas = extract(cells, domain, n)
            edges = [float(np.linalg.norm(pts[list(k)], axis=1).sum()) for k in adj]
            lengths = []
            for k in adj:
                a, b = k
                lengths.append(float(np.linalg.norm(pts[a] - pts[b])))
            lengths = np.array(lengths)
            print(f"    extracted edges: min={lengths.min():.2f}mm "
                  f"below 78mm: {int((lengths < 78.39).sum())} "
                  f"below 164mm: {int((lengths < 164.62).sum())}")
        except Exception as exc:  # noqa: BLE001
            print(f"--- {label} --- FAILED: {exc!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
