"""Visual-character metrics: the G0 accepted standard vs. what the software produces.

The G0 closure registered five visual-accepted paving samples
(``development/records/G0-CLOSURE/five-styles``). They are the acceptance
standard for the visual result. This measures every software path against
them on the properties a paving drawing actually shows:

  * size spread           - how much the stones differ in area
  * size distribution     - the area percentiles against the style profile
  * edge count            - the number of sides a stone shows
  * joint curvature       - arc length over chord length of every seam
  * joint straightness    - the share of seams that are practically straight
  * neighbour degree      - how many stones meet at a junction
  * hexagonal share       - the share of cells that are practically regular hexagons
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Polygon
from shapely.ops import polygonize_full

REPO = Path(r"D:/02Working software/CHATGPT/碎拼开发工作/Natural-Stone-Studio")

# The engine's own edge count and corner rules, so the measurement uses the
# same definition of "one edge" that the quality gate uses.
for _p in (REPO / "development/records/AB-VISUAL-RESTORE",
           REPO / "development/records/G0-FIVE-JUNCTIONS",
           REPO / "development/records/G0-LIVE-REGION"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))


def _bootstrap_engine():
    """Make the engine's own geometry rules importable."""
    try:
        from field_locked import bootstrap
        bootstrap()
    except Exception:
        pass


_bootstrap_engine()


def seam_curvature(points):
    """Arc length over chord length of one seam.

    A straight seam scores 1.0; a bowed seam scores more. The accepted
    paving has visibly curved joints, so this is the measure that separates
    the accepted character from a plain Voronoi mesh.
    """
    line = LineString(points)
    chord = max(
        float(np.hypot(points[0][0] - points[-1][0], points[0][1] - points[-1][1])),
        1e-9,
    )
    return line.length / chord


def angle_of(a, b, c):
    """Interior angle at b in degrees."""
    v1 = np.array(a) - np.array(b)
    v2 = np.array(c) - np.array(b)
    n1 = np.linalg.norm(v1)
    n2 = np.linalg.norm(v2)
    if n1 < 1e-12 or n2 < 1e-12:
        return 180.0
    cos = float(np.clip(np.dot(v1, v2) / (n1 * n2), -1.0, 1.0))
    return float(np.degrees(np.arccos(cos)))


def _effective_sides(face):
    """The number of edges a stone shows, measured by the engine's own rule.

    ``ring_edges.count`` merges the sampled points of one curve back into
    the single edge it represents, so a curved seam counts as one side.
    """
    try:
        from ring_edges import count
        return int(count(face))
    except Exception:
        return len(face.exterior.coords) - 1


def metrics(folder: Path, label: str) -> dict | None:
    geo = folder / "geometry.json"
    if not geo.exists():
        return None
    data = json.loads(geo.read_text(encoding="utf8"))
    edges = data["edges"]
    lines = [LineString(e["points"]) for e in edges]

    # faces and owners
    owners = {}
    for e in edges:
        for o in e["owners"]:
            owners.setdefault(o, []).append(e)
    areas = []
    sides = []
    owned = []
    for sid, own in owners.items():
        own_lines = [LineString(e["points"]) for e in own]
        try:
            polys, _, _, _ = polygonize_full(own_lines)
        except Exception:
            continue
        if len(polys.geoms) != 1:
            continue
        face = polys.geoms[0]
        areas.append(abs(face.area))
        # The number of sides a stone shows is the number of edges it owns:
        # a curved seam is sampled with many points but is still one side.
        owned.append(len(own))
        sides.append(_effective_sides(face))
    if not areas:
        return None
    a = np.array(areas, dtype=float)
    r = a / a.mean()

    # seam curvature
    curv = np.array([seam_curvature(e["points"]) for e in edges], dtype=float)
    internal = [e for e in edges if len(e["owners"]) == 2]
    icurv = np.array([seam_curvature(e["points"]) for e in internal], dtype=float)

    # junction degree over the node positions
    deg = Counter()
    for e in edges:
        for p in (e["points"][0], e["points"][-1]):
            deg[(round(p[0], 3), round(p[1], 3))] += 1
    degrees = np.array(list(deg.values()), dtype=float)

    # hexagon share: cells with six sides and all interior angles near 120
    hexish = 0
    angles_all = []
    for sid, own in owners.items():
        own_lines = [LineString(e["points"]) for e in own]
        try:
            polys, _, _, _ = polygonize_full(own_lines)
        except Exception:
            continue
        if len(polys.geoms) != 1:
            continue
        face = polys.geoms[0]
        try:
            from ring_edges import corners
            ring = [c.coords[0] if hasattr(c, "coords") else c for c in corners(face)]
        except Exception:
            continue
        if len(ring) != 6:
            continue
        ang = [angle_of(ring[i - 1], ring[i], ring[(i + 1) % 6]) for i in range(6)]
        angles_all.extend(ang)
        if all(abs(x - 120.0) <= 12.0 for x in ang):
            hexish += 1
    n_cells = len(sides)

    return {
        "label": label,
        "stones": n_cells,
        "area_cv": float(r.std()),
        "area_p5": float(np.percentile(r, 5)),
        "area_p50": float(np.percentile(r, 50)),
        "area_p95": float(np.percentile(r, 95)),
        "area_max_min": float(r.max() / r.min()),
        "owned_mean": float(np.mean(owned)),
        "owned_hist": dict(sorted(Counter(owned).items())),
        "sides_mean": float(np.mean(sides)),
        "sides_hist": dict(sorted(Counter(sides).items())),
        "seam_curve_mean": float(curv.mean()),
        "seam_curve_p50": float(np.percentile(curv, 50)),
        "seam_curve_p95": float(np.percentile(curv, 95)),
        "seam_straight_share": float(np.mean(curv < 1.002)),
        "internal_curve_mean": float(icurv.mean()),
        "internal_straight_share": float(np.mean(icurv < 1.002)),
        "degree_mean": float(degrees.mean()),
        "degree_hist": dict(sorted(Counter(int(d) for d in degrees).items())),
        "hex_share": hexish / max(n_cells, 1),
        "angle_p90_dev": float(np.percentile(np.abs(np.array(angles_all) - 120.0), 90))
        if angles_all else 0.0,
    }


def show(m):
    if not m:
        print("  (missing)")
        return
    print(f"  {m['label']}")
    print(f"     stones {m['stones']}   area CV {m['area_cv']:.3f}   "
          f"p5/p50/p95 {m['area_p5']:.2f}/{m['area_p50']:.2f}/{m['area_p95']:.2f}   "
          f"max/min {m['area_max_min']:.2f}")
    print(f"     edges owned per stone: mean {m['owned_mean']:.2f}   hist {m['owned_hist']}")
    print(f"     effective sides mean {m['sides_mean']:.2f}   hist {m['sides_hist']}")
    print(f"     seam curve mean {m['seam_curve_mean']:.4f}  p50 {m['seam_curve_p50']:.4f}  "
          f"p95 {m['seam_curve_p95']:.4f}   straight share {m['seam_straight_share']:.3f}")
    print(f"     internal curve mean {m['internal_curve_mean']:.4f}   "
          f"straight share {m['internal_straight_share']:.3f}")
    print(f"     junction degree mean {m['degree_mean']:.2f}   hist {m['degree_hist']}")
    print(f"     hexagon share {m['hex_share']:.3f}   angle p90 dev {m['angle_p90_dev']:.1f} deg")


if __name__ == "__main__":
    print("=" * 78)
    print("G0 VISUAL-ACCEPTED STANDARD (development/records/G0-CLOSURE/five-styles)")
    print("=" * 78)
    std = []
    for s in "ABCDE":
        m = metrics(REPO / "development/records/G0-CLOSURE/five-styles" / s, f"style {s}")
        std.append(m)
        show(m)
    if std:
        print("\n  STANDARD MEAN: "
              f"area CV {np.mean([x['area_cv'] for x in std]):.3f}   "
              f"seam curve {np.mean([x['seam_curve_mean'] for x in std]):.4f}   "
              f"straight share {np.mean([x['seam_straight_share'] for x in std]):.3f}   "
              f"hex share {np.mean([x['hex_share'] for x in std]):.3f}   "
              f"sides mean {np.mean([x['sides_mean'] for x in std]):.2f}")

    for arg in sys.argv[1:]:
        path = Path(arg)
        print("=" * 78)
        print(f"SOFTWARE OUTPUT: {path}")
        print("=" * 78)
        show(metrics(path, path.name))
