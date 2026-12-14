"""Build R5 (ellipse arc contour) and R6 (concave boundary + hole) fixtures.

Contours must satisfy native.collect/native.outline:
  - closed planar loops, every node degree 2
  - one simple outer region, optional holes
  - source entities keep their native DXF types (LINE/ARC/ELLIPSE/CIRCLE/LWPOLYLINE)
  - millimetre units (doc.units == 4)
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import ezdxf

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work" / "curve-inputs"


def ellipse_case(path):
    """Native ELLIPSE arc embedded in a straight-edged outer contour.

    Geometry note: native.collect samples an ellipse with
    radius = max(|major|, |minor|), so a wide flat ellipse yields many coarse
    chords with a large turn at each end. The semantic-angle clustering then
    splits one boundary edge into several corners and the stone count breaks.
    The accepted arc.dxf fixture avoids this: 5 chords, uniform 4.34deg turns.
    This fixture reproduces that regime: a 1200mm wide, 600mm tall elliptical
    arc gives 12 chords with a uniform 15deg turn, so the arc stays one
    semantic edge. The arc replaces the middle of the top edge and both ends
    land exactly on the adjacent straight edges.
    """
    doc = ezdxf.new("R2013", setup=True)
    doc.units = 4
    msp = doc.modelspace()
    x0, x1, bulge = 900.0, 2100.0, 600.0
    cx = (x0 + x1) / 2.0
    a = (x1 - x0) / 2.0
    b = bulge
    msp.add_line((0, 0), (3000, 0))
    msp.add_line((3000, 0), (3000, 1900))
    msp.add_line((0, 0), (0, 1900))
    msp.add_line((x0, 1900), (0, 1900))
    msp.add_line((3000, 1900), (x1, 1900))
    msp.add_ellipse(
        (cx, 1900), major_axis=(a, 0.0), ratio=b / a,
        start_param=0.0, end_param=math.pi,
    )
    doc.saveas(path)
    return {"major": a, "minor": b, "center": [cx, 1900],
            "arc_x": [x0, x1], "bulge": bulge, "top_y": 1900.0}


def concave_hole_case(path):
    """L-shaped concave boundary plus one circular hole."""
    doc = ezdxf.new("R2013", setup=True)
    doc.units = 4
    msp = doc.modelspace()
    pts = [
        (0, 0),
        (3000, 0),
        (3000, 2200),
        (1500, 2200),
        (1500, 1200),
        (0, 1200),
    ]
    poly = msp.add_lwpolyline(pts, close=True)
    # Inner hole, fully inside the L body.
    msp.add_circle((700, 550), 300)
    doc.saveas(path)
    return {"outline": pts, "hole": {"center": [700, 550], "r": 300}}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    made = {}
    p5 = OUT / "ellipse.dxf"
    p6 = OUT / "concave_hole.dxf"
    made["ellipse"] = ellipse_case(p5)
    made["concave_hole"] = concave_hole_case(p6)
    (ROOT / "solve" / "fixture_meta.json").write_text(
        json.dumps(made, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(made, ensure_ascii=False))


if __name__ == "__main__":
    main()
