"""The size distribution of a registered original, measured stone by stone.

The registered original is the ground truth of a style: it is the picture
the user gave, and its stones are the sizes the style is made of.  The
area quantiles that the frozen profile keeps are the areas of those
stones; what is missing for the grading rule is their length, because the
grading rule classifies a stone by its major length.

This script segments the registered original, measures every complete
stone's major length and area, and reports where the band edges have to
sit for the picture to show the area share the master specification
asks for: 35% large, 50% medium and 15% small.

The result is a share of the largest stone, so the edges keep their
proportions when the stock changes.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROFILES = ROOT / "development" / "records" / "G0-FIVE-JUNCTIONS" / "profiles.json"
STOCK_REFERENCE = Path(__file__).with_name("stock_reference.json")
REGISTER = ROOT / "references" / "ABCDE-ORIGINAL-IMAGE-REGISTER.md"

# The area shares of the master specification.
TARGET_AREA = {"P": 0.35, "M": 0.50, "S": 0.15}


def original_path(style):
    """The registered original of a style, with its digest."""
    import hashlib
    path = next((ROOT / "references" / "originals" / style).glob("*.webp"))
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    register = REGISTER.read_text(encoding="utf-8")
    if not any(line.startswith(f"| {style} |") and digest in line
               for line in register.splitlines()):
        raise ValueError("Original identity mismatch")
    return path, digest


def stones_of(style):
    """Every complete stone of the original, with its length and area."""
    import numpy as np
    from PIL import Image
    import scipy.ndimage as ndimage
    from shapely.geometry import MultiPoint

    path, digest = original_path(style)
    gray = np.asarray(Image.open(path).convert("L"))
    labels, _ = ndimage.label(gray > 140)
    labels[np.bincount(labels.ravel())[labels] < gray.size * .0005] = 0
    index = ndimage.distance_transform_edt(labels == 0, return_indices=True,
                                           return_distances=False)
    ids = labels[tuple(index)]
    border = set(np.r_[ids[0], ids[-1], ids[:, 0], ids[:, -1]])
    areas = np.bincount(ids.ravel())
    full = sorted(set(np.flatnonzero(areas)) - border)
    rows = []
    for label in full:
        points = np.argwhere(ids == label).astype(float)
        hull = MultiPoint(points).convex_hull
        rect = hull.minimum_rotated_rectangle
        coords = list(rect.exterior.coords)[:-1]
        sides = [math.hypot(b[0] - a[0], b[1] - a[1])
                 for a, b in zip(coords, coords[1:] + coords[:1])]
        major = max(sides)
        area = hull.area
        rows.append(dict(stone_id=int(label), major_mm=float(major),
                         area_mm2=float(area)))
    return rows, digest


def edges_for_target(rows, target):
    """The band edges that give the picture the area share it is asked for.

    The edges are shares of the largest stone, so they travel with the
    stock size.  The small band holds the stones below the first edge, so
    its edge is the one that leaves the wanted share of the area below
    it; the medium band sits between the two edges.
    """
    largest = max(row["major_mm"] for row in rows)
    total_area = sum(row["area_mm2"] for row in rows)
    ordered = sorted(rows, key=lambda row: row["major_mm"])

    def share_below(edge):
        return sum(row["area_mm2"] for row in ordered
                   if row["major_mm"] <= edge) / total_area

    def edge_for_share(share):
        """The edge whose lower stones hold the wanted area share."""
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
    return largest, small_edge, medium_edge


def main():
    profiles = json.loads(PROFILES.read_bytes())
    print("Where the band edges have to sit, per style, for the registered")
    print("original to show the specification's area share (35/50/15).")
    print("The edges are a share of the largest stone of the picture.")
    print()
    for style in "ABCDE":
        rows, digest = stones_of(style)
        largest, small_edge, medium_edge = edges_for_target(rows, TARGET_AREA)
        print(f"style {style}  {len(rows)} complete stones  "
              f"largest {largest:.1f} px")
        print(f"  S up to {small_edge / largest:.3f} of the largest"
              f"   M up to {medium_edge / largest:.3f}   P above")
        print(f"  in millimetres at a 1800 mm largest board:"
              f"  S<{small_edge / largest * 1800:.0f}"
              f"  M<{medium_edge / largest * 1800:.0f}"
              f"  P<={1800}")
        print()


if __name__ == "__main__":
    main()
