"""Where the P/M/S bands sit, and what share of the plan each one holds.

The master specification states the P/M/S targets as an area share:
35% large, 50% medium and 15% small, allowed 30-40% / 45-55% / 10-20%.
It also states the size reference of each band: a small board is 200-600
mm, a medium board 400-1200 mm and a large board up to 1800 mm.

Those millimetres belong to the largest board of the reference stock.
The stock the user brings is a variable, and the largest board the stock
allows is a variable with it, so the bands cannot be absolute millimetres
any more.  What stays constant is the picture: the registered original
is the only place where the size distribution of a style is known, and it
is known in its own units.

This module therefore does two things.

  * It reads the band edges of a style as a share of its largest stone.
    The edges were measured on the registered original so that the
    picture shows the area share the specification asks for.  A share
    travels with the stock: the largest board the stock allows sets the
    millimetres, and the edges follow it.

  * It reads the count share of each band from the same picture, so the
    share of the plan that each band holds is the one the picture shows
    and not a fixed number that happens to suit one stock size.

The picture is the anchor and the stock is the scale.  A plan that only
changed its stock size keeps its size distribution, and a plan that
changed its style keeps the proportions of that style.
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAND_REFERENCE = HERE / "grade_band_reference.json"

# The area share of each band, from the master specification.
SPEC_AREA_SHARE = {"P": 0.35, "M": 0.50, "S": 0.15}

# The area share each band is allowed to hold.
SPEC_AREA_TOLERANCE = {"P": (0.30, 0.40), "M": (0.45, 0.55), "S": (0.10, 0.20)}


def band_reference(style):
    """The measured band edges of a style, as shares of its largest stone."""
    data = json.loads(BAND_REFERENCE.read_bytes())
    if style not in data:
        raise ValueError(f"No band reference for style {style}")
    return data[style]


def band_shares(style):
    """The two band edges of a style, as shares of its largest stone.

    The first edge ends the small band, the second ends the medium band.
    Above the second edge the stones are large.
    """
    reference = band_reference(style)
    return reference["small_edge"], reference["medium_edge"]


def band_edges_mm(style, largest_mm):
    """The band edges in millimetres, for a largest board of this size.

    The edges are a share of the largest board, so the bands keep their
    proportions when the stock changes and only their millimetres move.

    The upper edge of the large band is not part of this: a stone can be
    laid diagonally in the stock, so a stone of a plan can be longer than
    the largest board the stock allows.  The upper edge is the diagonal
    of the stock, which no stone can pass.
    """
    small_share, medium_share = band_shares(style)
    if largest_mm <= 0:
        raise ValueError("Invalid largest board")
    return (small_share * largest_mm, medium_share * largest_mm)


def large_band_upper_mm(stock_long_mm, stock_short_mm):
    """The length above which a stone cannot be a large board.

    A stone is laid in the stock at the angle that fits it best, so its
    length is bounded by the diagonal of the stock and not by its long
    side.  The large band therefore reaches the diagonal, and no stone
    of a plan falls outside the bands.
    """
    import math
    return math.hypot(float(stock_long_mm), float(stock_short_mm))


def band_count_share(style):
    """The share of the stones that belongs to each band, per the picture."""
    reference = band_reference(style)
    return dict(reference["count_share"])


def band_area_share(style):
    """The share of the area that belongs to each band, per the picture."""
    reference = band_reference(style)
    return dict(reference["area_share"])


def classify(length_mm, style, largest_mm):
    """The band a stone of this length belongs to."""
    small_edge, medium_edge = band_edges_mm(style, largest_mm)
    if length_mm < small_edge:
        return "S"
    if length_mm < medium_edge:
        return "M"
    return "P"


def reference_largest_mm(style, digest):
    """The largest board of a style at the reference stock.

    The registered original gives the largest stone of a style in its own
    units; the reference turns it into millimetres at the reference stock,
    which is the size the specification's millimetres were written for.
    """
    reference = band_reference(style)
    if reference["sha256"] != digest:
        raise ValueError("Wrong original for the band reference")
    return reference["reference_largest_mm"]


def evaluate_area_share(grade_area):
    """Check the final stone area shares against the master specification."""
    import math

    shares = {key: float(grade_area.get(f"Grade.{key}", 0.0))
              for key in SPEC_AREA_TOLERANCE}
    outside = [key for key, (low, high) in SPEC_AREA_TOLERANCE.items()
               if not low <= shares[key] <= high]
    complete = (set(grade_area) <= {f"Grade.{key}" for key in shares}
                and math.isclose(sum(shares.values()), 1.0, abs_tol=1e-9))
    return dict(area_share=shares, outside=outside, complete=complete,
                passed=bool(complete and not outside))
