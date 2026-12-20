"""Measure and register the P/M/S band edges of every style.

The band edges have to be measured on real stones, because the grading
rule classifies a stone by the minimum rotated rectangle of the stone
itself, and a picture's pixels are not that.

The measurement runs on the production layouts of the repository: the
real engine, the real stones, at the reference stock.  The edges are
then written as a share of the largest board the stock allows, so they
travel with the stock: a larger stock gives larger bands, in the same
proportion, and the size distribution of the plan does not change.

Several independent runs of the same style are measured and the median
is taken, so the registered edges do not depend on one seed.
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE.parents[1] / "runs"
STOCK_REFERENCE = HERE / "stock_reference.json"
OUTPUT = HERE / "grade_band_reference.json"

# The area share of each band, from the master specification.
TARGET_AREA = {"P": 0.35, "M": 0.50, "S": 0.15}

# The stock the edges are measured at, and the runs of that stock.
REFERENCE_STOCK = (1800.0, 1200.0)
RUN_TAGS = ("FX", "GX", "FW", "NEW", "FY")


def stones_of(geometry_path: Path):
    """The stone polygons of a finished layout."""
    from shapely.geometry import LineString
    from shapely.ops import polygonize_full

    data = json.loads(geometry_path.read_text(encoding="utf-8"))
    lines = [LineString(edge["points"]) for edge in data["edges"]]
    polys, _, _, _ = polygonize_full(lines)
    return [p for p in polys.geoms if p.area > 0], data


def major_of(polygon):
    """The length the grading rule measures."""
    import math
    rect = polygon.minimum_rotated_rectangle
    coords = list(rect.exterior.coords)[:-1]
    sides = [math.hypot(b[0] - a[0], b[1] - a[1])
             for a, b in zip(coords, coords[1:] + coords[:1])]
    return max(sides)


def edges_for_target(stones, target):
    """The two edges that give the wanted area share, and the counts."""
    total_area = sum(p.area for p in stones)
    largest = max(major_of(p) for p in stones)

    def share_below(edge):
        return sum(p.area for p in stones if major_of(p) <= edge) / total_area

    def edge_for_share(share):
        lo, hi = 0.0, largest
        for _ in range(80):
            mid = (lo + hi) / 2
            if share_below(mid) < share:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    small_edge = edge_for_share(target["S"])
    medium_edge = edge_for_share(target["S"] + target["M"])
    counts = {"P": 0, "M": 0, "S": 0}
    areas = {"P": 0.0, "M": 0.0, "S": 0.0}
    for polygon in stones:
        length = major_of(polygon)
        name = "S" if length < small_edge else ("M" if length < medium_edge else "P")
        counts[name] += 1
        areas[name] += polygon.area
    total = sum(counts.values())
    return {
        "largest_mm": largest,
        "small_edge": small_edge,
        "medium_edge": medium_edge,
        "count_share": {k: v / total for k, v in counts.items()},
        "area_share": {k: v / total_area for k, v in areas.items()},
    }


def candidates(style):
    """The production layouts of a style at the reference stock."""
    found = []
    for tag in RUN_TAGS:
        for folder in sorted(RUNS.glob(f"{tag}_{style}_*")):
            path = folder / "actual" / "geometry.json"
            if not path.exists():
                continue
            request = folder / "request.json"
            if request.exists():
                size = json.loads(request.read_text(encoding="utf-8")).get("size")
                if size and sorted(size, reverse=True) != sorted(REFERENCE_STOCK, reverse=True):
                    continue
            found.append(path)
    return found


def main():
    from largest_stone_scale import largest_stone_in_stock

    reference = json.loads(STOCK_REFERENCE.read_bytes())
    out = {}
    for style in "ABCDE":
        largest_board = largest_stone_in_stock(style, REFERENCE_STOCK)["peak_long_mm"]
        samples = []
        for path in candidates(style):
            stones, data = stones_of(path)
            if len(stones) < 50:
                continue
            measured = edges_for_target(stones, TARGET_AREA)
            samples.append((
                measured["small_edge"] / largest_board,
                measured["medium_edge"] / largest_board,
                measured["count_share"],
                measured["area_share"],
                len(stones),
                path.parent.parent.name,
            ))
        if not samples:
            raise SystemExit(f"No production layout for style {style}")
        small = sorted(sample[0] for sample in samples)
        medium = sorted(sample[1] for sample in samples)
        middle = len(samples) // 2
        out[style] = {
            "sha256": reference[style]["sha256"],
            "reference_largest_mm": round(largest_board, 4),
            "small_edge": round(small[middle], 6),
            "medium_edge": round(medium[middle], 6),
            "count_share": {k: round(v, 4) for k, v in samples[middle][2].items()},
            "area_share": {k: round(v, 4) for k, v in samples[middle][3].items()},
            "samples": len(samples),
            "spread": {
                "small_edge": round(small[-1] - small[0], 6),
                "medium_edge": round(medium[-1] - medium[0], 6),
            },
            "measured_on": [sample[5] for sample in samples],
        }
        print(f"style {style}  {len(samples)} layouts  largest board {largest_board:.1f} mm")
        print(f"  small edge < {out[style]['small_edge']:.4f}"
              f"   medium edge < {out[style]['medium_edge']:.4f}"
              f"   (spread {out[style]['spread']['small_edge']:.4f}"
              f" / {out[style]['spread']['medium_edge']:.4f})")
        print(f"  area share   P {out[style]['area_share']['P']:.3f}"
              f"  M {out[style]['area_share']['M']:.3f}"
              f"  S {out[style]['area_share']['S']:.3f}")
    OUTPUT.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"written to {OUTPUT}")


if __name__ == "__main__":
    main()
