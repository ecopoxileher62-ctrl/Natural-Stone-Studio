"""Test relaxation strategies for the width of the partition cells.

Plain centroid relaxation improves the narrowest cell by a large margin
but does not always clear the 200 mm limit. This probe compares several
relaxation targets so the choice is made on measurement: for each cell the
centre is moved towards a point that widens that cell, and the result is
accepted only when no cell breaks.

Usage:
    py -3.12 probe_relax.py [fixture.dxf] [seeds]
"""
from __future__ import annotations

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


def widths(cells, unit):
    out = []
    for cell in cells:
        coords = np.asarray(cell.exterior.coords)[:-1]
        d = np.linalg.norm(coords[:, None, :] - coords[None, :, :], axis=2).max()
        out.append(cell.area / d * unit if d else 0.0)
    return np.array(out)


def farthest_centres(region, n, seed, pool_size=256):
    rng = np.random.default_rng(seed)
    xmin, ymin, xmax, ymax = region.bounds
    centres = []
    for _ in range(n):
        pool = rng.uniform([xmin, ymin], [xmax, ymax], (pool_size, 2))
        pool = np.array([p for p in pool if region.contains(Point(p))])
        if centres:
            d = ((pool[:, None, :] - np.array(centres)) ** 2).sum(axis=2).min(axis=1)
            centres.append(pool[np.argmax(d)])
        else:
            centres.append(pool[0])
    return np.array(centres)


def relax(centres, region, unit, n, rounds, mode):
    current = np.array(centres, copy=True)
    best = current.copy()
    best_score = None
    for _ in range(rounds):
        cells = power_cells(current, np.zeros(n), region)
        if any(c.is_empty or c.geom_type != "Polygon" or c.interiors for c in cells):
            break
        w = widths(cells, unit)
        score = (w < LIMIT).sum() * 1e6 + w.min()
        if best_score is None or score < best_score:
            best_score = score
            best = current.copy()
        moved = False
        for i, cell in enumerate(cells):
            centroid = np.array(cell.centroid.coords[0])
            if not region.contains(Point(centroid)):
                continue
            if mode == "centroid":
                target = centroid
            elif mode == "midpoint":
                # halfway between the centre and the centroid: a damped step
                target = 0.5 * current[i] + 0.5 * centroid
            elif mode == "shrink":
                # pull the centre towards the centroid of the cell's short
                # direction, which is what makes the cell narrow
                coords = np.asarray(cell.exterior.coords)[:-1]
                d = np.linalg.norm(coords[:, None, :] - coords[None, :, :], axis=2)
                a, b = np.unravel_index(d.argmax(), d.shape)
                axis = coords[b] - coords[a]
                norm = np.linalg.norm(axis)
                axis = axis / norm if norm else np.array([1.0, 0.0])
                normal = np.array([-axis[1], axis[0]])
                projections = (coords - centroid) @ normal
                pick = coords[np.argmax(np.abs(projections))]
                target = 0.5 * centroid + 0.5 * pick
            else:
                target = centroid
            if region.contains(Point(target)):
                current[i] = target
                moved = True
        if not moved:
            break
    return best, best_score


def main() -> int:
    fixture = Path(sys.argv[1]) if len(sys.argv) > 1 else \
        SUPPORT / "work" / "curve-inputs" / "concave_hole.dxf"
    seeds = [int(s) for s in sys.argv[2].split(",")] if len(sys.argv) > 2 else [43, 11, 7, 23]
    doc = ezdxf.readfile(fixture)
    curves = collect(doc.modelspace())
    original, _ = outline(curves)
    origin = np.array(original.bounds[:2])
    domain = translate(original, *-origin)
    n = 38
    unit = np.sqrt(domain.area / n)
    x0, y0, _, _ = domain.bounds
    region = scale(translate(domain, -x0, -y0), 1 / unit, 1 / unit, origin=(0, 0))
    print(f"fixture={fixture.name} n={n}")
    for mode in ("centroid", "midpoint", "shrink"):
        for seed in seeds:
            centres = farthest_centres(region, n, seed)
            _, score = relax(centres, region, unit, n, 40, mode)
            print(f"  {mode:9s} seed{seed:3d}: score={score:.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
