"""How much do the joints actually bow? The visual acceptance measure.

The arc-length over chord-length ratio counts any wiggle as curvature, so
a seam that jitters along a straight line scores the same as a seam that
bows in one clean arc. What a drawing shows is the bow: how far the seam
leaves the straight line between its own ends, measured against that line.

This measures the accepted G0 samples and the software output on the same
basis, and also counts the stones per square metre and the size of the
stones, so a scale illusion cannot hide behind the picture.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import LineString
from shapely.ops import polygonize_full

REPO = Path(r"D:/02Working software/CHATGPT/碎拼开发工作/Natural-Stone-Studio")


def bow(points) -> float:
    """Maximum distance from the chord, as a share of the chord length."""
    pts = np.asarray(points, dtype=float)
    if len(pts) < 3:
        return 0.0
    a, b = pts[0], pts[-1]
    chord = float(np.hypot(*(b - a)))
    if chord < 1e-9:
        return 0.0
    direction = (b - a) / chord
    normal = np.array([-direction[1], direction[0]])
    offsets = np.abs((pts - a) @ normal)
    return float(offsets.max() / chord)


def measure(folder: Path, label: str) -> dict:
    data = json.loads((folder / "geometry.json").read_text(encoding="utf8"))
    edges = data["edges"]
    area_mm2 = float(data["width"]) * float(data["height"])
    internal = [e for e in edges if len(e["owners"]) == 2]
    boundary = [e for e in edges if len(e["owners"]) == 1]

    bows = np.array([bow(e["points"]) for e in internal], dtype=float)
    bbows = np.array([bow(e["points"]) for e in boundary], dtype=float)

    owners = {}
    for e in edges:
        for o in e["owners"]:
            owners.setdefault(o, []).append(e)
    faces = []
    for sid, own in owners.items():
        lines = [LineString(e["points"]) for e in own]
        try:
            polys, _, _, _ = polygonize_full(lines)
        except Exception:
            continue
        if len(polys.geoms) != 1:
            continue
        faces.append(polys.geoms[0])
    ar = np.array([f.area for f in faces], dtype=float)
    rel = ar / ar.mean()

    # cell width: the shorter side of the minimum rotated rectangle
    widths = []
    for f in faces:
        mrr = f.minimum_rotated_rectangle
        c = list(mrr.exterior.coords)
        sides = []
        for i in range(len(c) - 1):
            sides.append(float(np.hypot(c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1])))
        widths.append(min(sides[:2]) if len(sides) >= 2 else 0.0)
    widths = np.array(widths)

    return {
        "label": label,
        "stones": len(faces),
        "density": len(faces) / (area_mm2 / 1e6),
        "mean_area_mm2": float(ar.mean()),
        "area_cv": float(rel.std()),
        "area_p5": float(np.percentile(rel, 5)),
        "area_p95": float(np.percentile(rel, 95)),
        "cell_width_mean": float(widths.mean()),
        "cell_width_p10": float(np.percentile(widths, 10)),
        "cell_width_p90": float(np.percentile(widths, 90)),
        "internal_bow_mean": float(bows.mean()),
        "internal_bow_p90": float(np.percentile(bows, 90)),
        "internal_bow_max": float(bows.max()),
        "internal_straight_share": float(np.mean(bows < 0.01)),
        "boundary_bow_mean": float(bbows.mean()) if len(bbows) else 0.0,
    }


def show(m):
    print(f"  {m['label']}")
    print(f"     stones {m['stones']}   density {m['density']:.2f} /m²   "
          f"mean stone {m['mean_area_mm2']/1e6:.4f} m²   "
          f"cell width {m['cell_width_mean']:.0f} mm (p10 {m['cell_width_p10']:.0f}, "
          f"p90 {m['cell_width_p90']:.0f})")
    print(f"     size spread: CV {m['area_cv']:.3f}   p5 {m['area_p5']:.2f}   "
          f"p95 {m['area_p95']:.2f}")
    print(f"     joint bow (share of chord): mean {m['internal_bow_mean']:.4f}   "
          f"p90 {m['internal_bow_p90']:.4f}   max {m['internal_bow_max']:.4f}   "
          f"straight share {m['internal_straight_share']:.3f}")
    print(f"     boundary bow mean {m['boundary_bow_mean']:.4f}")


if __name__ == "__main__":
    print("G0 VISUAL-ACCEPTED STANDARD")
    rows = []
    for s in "ABCDE":
        m = measure(REPO / "development/records/G0-CLOSURE/five-styles" / s, f"style {s}")
        rows.append(m)
        show(m)
    print(f"\n  STANDARD MEAN  bow {np.mean([r['internal_bow_mean'] for r in rows]):.4f}  "
          f"straight share {np.mean([r['internal_straight_share'] for r in rows]):.3f}  "
          f"area CV {np.mean([r['area_cv'] for r in rows]):.3f}")
    for arg in sys.argv[1:]:
        p = Path(arg)
        print("-" * 78)
        show(measure(p, p.name))
