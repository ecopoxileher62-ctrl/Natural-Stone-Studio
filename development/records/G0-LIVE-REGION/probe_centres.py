"""Compare centre placement strategies for the partition.

The partition is a power diagram over hand-placed centres, so the centre
placement decides how elongated the resulting cells are. This probe runs
several strategies on the same sample and reports the effective width of
the resulting cells, because the grading limit is a width.

Usage:
    py -3.12 probe_centres.py [fixture.dxf] [seeds]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from shapely.affinity import scale, translate
from shapely.geometry import Point

HERE = Path(__file__).resolve().parent
for extra in (HERE.parent / "G0-FIVE-JUNCTIONS",
              HERE.parent / "AB-VISUAL-RESTORE",
              HERE.parent / "G0-BOUNDARY-PROTOTYPE"):
    sys.path.insert(0, str(extra))

import ezdxf  # noqa: E402
from native import collect, outline  # noqa: E402
from prototype import power_cells  # noqa: E402

SUPPORT = HERE.parent / "G0-CURVE-SUPPORT"
LIMIT = 200.0


def cell_width(polygon):
    coords = np.asarray(polygon.exterior.coords)[:-1]
    d = np.linalg.norm(coords[:, None, :] - coords[None, :, :], axis=2).max()
    return polygon.area / d if d else 0.0


def farthest_centres(region, n, seed):
    rng = np.random.default_rng(seed)
    xmin, ymin, xmax, ymax = region.bounds
    centres = []
    for _ in range(n):
        pool = rng.uniform([xmin, ymin], [xmax, ymax], (512, 2))
        pool = np.array([p for p in pool if region.contains(Point(p))])
        if not len(pool):
            raise ValueError("no interior candidate")
        if centres:
            d = ((pool[:, None, :] - np.array(centres)) ** 2).sum(axis=2).min(axis=1)
            centres.append(pool[np.argmax(d)])
        else:
            centres.append(pool[0])
    return np.array(centres)


def lloyd(region, n, seed, rounds=12):
    centres = farthest_centres(region, n, seed)
    for _ in range(rounds):
        cells = power_cells(centres, np.zeros(n), region)
        broken = False
        for i, cell in enumerate(cells):
            if cell.is_empty or cell.geom_type != "Polygon":
                broken = True
                break
            centroid = np.array(cell.centroid.coords[0])
            if region.contains(Point(centroid)):
                centres[i] = centroid
        if broken:
            break
    return centres


def report(label, region, unit, n, seed):
    centres = lloyd(region, n, seed)
    cells = power_cells(centres, np.zeros(n), region)
    widths = [cell_width(c) * unit for c in cells]
    areas = [c.area * unit ** 2 for c in cells]
    print(f"  {label:8s} seed{seed}: min_width={min(widths):7.1f} "
          f"below{int(LIMIT)}={sum(w < LIMIT for w in widths):2d}/{n} "
          f"std_width={np.std(widths):6.1f} "
          f"area_min={min(areas):7.0f} area_max={max(areas):7.0f}")
    return widths


def main() -> int:
    fixture = Path(sys.argv[1]) if len(sys.argv) > 1 else \
        SUPPORT / "work" / "curve-inputs" / "concave_hole.dxf"
    seeds = [int(s) for s in sys.argv[2].split(",")] if len(sys.argv) > 2 else [43, 11, 7]
    doc = ezdxf.readfile(fixture)
    curves = collect(doc.modelspace())
    original, _ = outline(curves)
    origin = np.array(original.bounds[:2])
    domain = translate(original, *-origin)
    n = 38
    unit = np.sqrt(domain.area / n)
    x0, y0, _, _ = domain.bounds
    region = scale(translate(domain, -x0, -y0), 1 / unit, 1 / unit, origin=(0, 0))
    print(f"fixture={fixture.name} n={n} unit={unit:.1f}")
    for seed in seeds:
        report("lloyd", region, unit, n, seed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
