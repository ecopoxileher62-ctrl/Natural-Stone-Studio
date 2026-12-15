"""Measure the effective width of every partition cell and every final stone.

The grading limit is a width, not an area: a Grade.S stone needs an
effective width of at least 200 mm, and the effective width is
area / major length. A cell can therefore be large enough in area and
still fail, because it is long and thin. This probe reports the width
distribution of the partition cells and of the finished stones, so the
stage that breaks the limit is identified by measurement.

Usage:
    py -3.12 probe_width.py [fixture.dxf] [seed] [stones]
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
from regions import extract, partition  # noqa: E402
from prototype import scaffold  # noqa: E402

SUPPORT = HERE.parent / "G0-CURVE-SUPPORT"
PROFILES = HERE.parent / "G0-FIVE-JUNCTIONS" / "profiles.json"
LIMIT = 200.0


def width_of(polygon):
    """Effective width as the grader defines it: area over major length."""
    from shapely.geometry import MultiPoint
    coords = np.asarray(polygon.exterior.coords)[:-1]
    # Major length is the longest distance between two vertices.
    d = np.linalg.norm(coords[:, None, :] - coords[None, :, :], axis=2)
    major = float(d.max())
    return polygon.area / major if major else 0.0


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
    cells, unit = scaffold(domain, n, seed, profile, 10 ** 12)
    rows = []
    for i, cell in enumerate(cells):
        w = width_of(cell)
        rows.append(dict(id=i, area=round(cell.area, 1),
                         width=round(w, 2),
                         major=round(cell.area / w if w else 0, 1)))
    rows.sort(key=lambda r: r["width"])
    print(f"fixture={fixture.name} seed={seed} n={n}")
    print(f"partition cells: min width={rows[0]['width']:.2f}  "
          f"below {LIMIT}: {sum(r['width'] < LIMIT for r in rows)}/{len(rows)}")
    for r in rows[:8]:
        print("   ", json.dumps(r, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
