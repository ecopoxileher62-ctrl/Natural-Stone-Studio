"""Decompose the curve path stage by stage on a fixed native-curve sample.

Reports, per stage (partition / optimize / allocate), the effective width and
edge count of every stone that breaks the grading limit, so the loss term
responsible for a narrow stone is identified from measurement rather than
from reading the objective function.

Usage:
    py -3.12 diagnose_narrow.py [fixture.dxf] [seed] [stones]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from shapely.affinity import translate
from shapely.geometry import LineString

HERE = Path(__file__).resolve().parent
for extra in (HERE.parent / "G0-FIVE-JUNCTIONS",
              HERE.parent / "AB-VISUAL-RESTORE",
              HERE.parent / "G0-BOUNDARY-PROTOTYPE"):
    sys.path.insert(0, str(extra))

import ezdxf  # noqa: E402
from native import collect, outline  # noqa: E402
from regions import ALIGNED, allocate, partition  # noqa: E402
from slide import optimize  # noqa: E402
from field_limits import stone  # noqa: E402
from ring_edges import count  # noqa: E402

SUPPORT = HERE.parent / "G0-CURVE-SUPPORT"
PROFILES = HERE.parent / "G0-FIVE-JUNCTIONS" / "profiles.json"
NET = [1170.0, 570.0]
LIMIT = 200.0


def measure(points, adj, n):
    rows = []
    keys = list(adj.keys())
    for i in range(n):
        owned = [j for j, o in enumerate(adj.values()) if i in o]
        lines = [LineString(points[list(keys[j])]) for j in owned]
        try:
            st = stone(lines)
        except ValueError as exc:
            rows.append(dict(id=i, error=repr(exc)))
            continue
        rows.append(dict(
            id=i,
            area=round(st["face"].area, 1),
            width=round(st["measure"].effective_width_mm, 3),
            major=round(st["measure"].major_length_mm, 3),
            aspect=round(st["measure"].aspect_ratio, 4),
            edges=count(st["face"]),
            dual=st["measure"].effective_edge_count,
            grade=str(st["grade"]),
        ))
    return rows


def report(label, rows):
    print(f"--- {label} ---")
    bad = [r for r in rows if "error" in r or r["width"] < LIMIT or r["edges"] > 8]
    for r in bad:
        print("   ", json.dumps(r, ensure_ascii=False))
    widths = [r["width"] for r in rows if "error" not in r]
    print(f"    min width={min(widths):.3f}  under_limit={sum(w < LIMIT for w in widths)}")
    return bad


def main() -> int:
    fixture = Path(sys.argv[1]) if len(sys.argv) > 1 else \
        SUPPORT / "work" / "curve-inputs" / "concave_hole.dxf"
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 43
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 38
    doc = ezdxf.readfile(fixture)
    curves = collect(doc.modelspace())
    original, segments = outline(curves)
    origin = np.array(original.bounds[:2])
    domain = translate(original, *-origin)
    w, h = domain.bounds[2:]
    profile = json.loads(PROFILES.read_bytes())["A"]
    pts, adj, areas, unit, route = partition(domain, n, seed, profile, 10 ** 12)
    print(f"fixture={fixture.name} seed={seed} n={n} route={route}")
    print(f"domain area={domain.area:.0f} mean={domain.area / n:.0f} unit={unit:.3f}")
    report("partition", measure(pts, adj, n))
    pts2 = optimize(pts, adj, w, h, n, unit, areas / unit ** 2, ALIGNED, NET, domain)
    report("optimize", measure(pts2, adj, n))
    allocate(pts2, adj, "A", seed, profile, unit, NET, 10 ** 12)
    report("allocate", measure(pts2, adj, n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
