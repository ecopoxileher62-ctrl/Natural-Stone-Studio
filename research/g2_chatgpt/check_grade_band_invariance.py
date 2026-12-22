"""Does the P/M/S distribution stay the same when the stock changes?

The master specification states the bands against the largest board, so a
plan that only changed its stock size must keep the size distribution its
picture shows.  This script checks that on the real layouts of the
repository: it rebuilds the stones of a finished layout, grades them
against the bands of the stock that produced it, and grades the same
stones against the bands of another stock.

A layout whose stones were only scaled has to keep its distribution.  The
script therefore also scales a layout and checks that its distribution
follows.
"""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def rebuild_stones(geometry_path: Path):
    """The stone polygons of a finished layout, in millimetres."""
    from shapely.geometry import LineString
    from shapely.ops import polygonize_full

    data = json.loads(geometry_path.read_text(encoding="utf-8"))
    lines = [LineString(edge["points"]) for edge in data["edges"]]
    polys, _, _, _ = polygonize_full(lines)
    return [p for p in polys.geoms if p.area > 0], data


def major_of(polygon):
    """The length the grading rule measures."""
    rect = polygon.minimum_rotated_rectangle
    coords = list(rect.exterior.coords)[:-1]
    sides = [math.hypot(b[0] - a[0], b[1] - a[1])
             for a, b in zip(coords, coords[1:] + coords[:1])]
    return max(sides)


def distribution(stones, style, largest_mm, upper_mm=None):
    """The count and area share of each band."""
    from grade_bands import band_edges_mm

    small_edge, medium_edge = band_edges_mm(style, largest_mm)
    upper = upper_mm if upper_mm is not None else largest_mm
    counts = Counter()
    areas = Counter()
    total_area = 0.0
    for polygon in stones:
        length = major_of(polygon)
        total_area += polygon.area
        if length < small_edge:
            name = "S"
        elif length < medium_edge:
            name = "M"
        else:
            name = "P"
        counts[name] += 1
        areas[name] += polygon.area
    total = sum(counts.values())
    return {
        "count_ratio": {k: round(counts[k] / total, 4) for k in ("P", "M", "S")},
        "area_ratio": {k: round(areas[k] / total_area, 4) for k in ("P", "M", "S")},
    }


def scaled_stones(stones, factor):
    """The same stones, only larger."""
    from shapely.affinity import scale as shapely_scale
    return [shapely_scale(polygon, factor, factor) for polygon in stones]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("geometry", type=Path)
    parser.add_argument("--stock", nargs=2, type=float, required=True,
                        help="the stock that produced this layout")
    parser.add_argument("--scale", nargs=2, type=float, default=None,
                        help="another stock, to check the bands follow it")
    args = parser.parse_args()

    from largest_stone_scale import largest_stone_in_stock
    from grade_bands import large_band_upper_mm

    stones, data = rebuild_stones(args.geometry)
    style = data.get("style", "A")
    own = largest_stone_in_stock(style, tuple(args.stock))
    upper = large_band_upper_mm(*sorted(args.stock, reverse=True))
    print(f"{args.geometry}")
    print(f"  style {style}  {len(stones)} stones  stock {args.stock[0]:.0f}x{args.stock[1]:.0f}")
    print(f"  largest board of this stock: {own['peak_long_mm']:.1f} mm"
          f"   upper edge {upper:.1f} mm")
    row = distribution(stones, style, own["peak_long_mm"], upper)
    print(f"  count share  P {row['count_ratio']['P']:.3f}"
          f"  M {row['count_ratio']['M']:.3f}  S {row['count_ratio']['S']:.3f}")
    print(f"  area share   P {row['area_ratio']['P']:.3f}"
          f"  M {row['area_ratio']['M']:.3f}  S {row['area_ratio']['S']:.3f}")

    if args.scale:
        other = largest_stone_in_stock(style, tuple(args.scale))
        ratio = other["peak_long_mm"] / own["peak_long_mm"]
        other_upper = large_band_upper_mm(*sorted(args.scale, reverse=True))
        print()
        print(f"  the same stones at the bands of {args.scale[0]:.0f}x{args.scale[1]:.0f}"
              f" (largest {other['peak_long_mm']:.1f} mm, ratio {ratio:.4f}):")
        grown = distribution(scaled_stones(stones, ratio), style,
                             other["peak_long_mm"], other_upper)
        print(f"  count share  P {grown['count_ratio']['P']:.3f}"
              f"  M {grown['count_ratio']['M']:.3f}  S {grown['count_ratio']['S']:.3f}")
        print(f"  area share   P {grown['area_ratio']['P']:.3f}"
              f"  M {grown['area_ratio']['M']:.3f}  S {grown['area_ratio']['S']:.3f}")
        drift = max(abs(grown["area_ratio"][k] - row["area_ratio"][k])
                    for k in ("P", "M", "S"))
        print(f"  area share drift: {drift:.4f}")


if __name__ == "__main__":
    main()
