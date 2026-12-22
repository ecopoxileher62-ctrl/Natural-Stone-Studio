"""Absolute scale from the largest complete stone of one registered style.

The user sizes the stock so that the largest stone of the chosen style can
be cut from it. The stock therefore decides one number: the size of the
largest stone. Every other stone follows from it, because the style's own
size ratios are a property of the original picture and do not change with
the size.

The largest stone is measured from the registered original, so it can be
rotated into the stock. The engine fits a stone into the stock by rotating
it, so the size that counts is the one that fits at the best angle and not
the one that fits square to the stock.
"""
from pathlib import Path
import math
import json


def plan_scale(style, digest, area, stock, piece_count=None):
    """The size of the stones of this style, at the size the stock allows.

    The largest stone of the style is fitted into the stock, with the
    rotation the engine itself uses when it checks a stone against the
    size limits. The scale of the whole style follows from that one stone,
    so every other stone keeps the ratio the original picture shows.

    ``piece_count`` is the density the caller wants, normally the frozen G0
    one for this style and area. It is passed in rather than derived here,
    because the stock size must never change how many stones the picture
    shows. When it is omitted the count falls back to the size the stock
    allows, which is what a direct call has always done.
    """
    from largest_stone_scale import largest_stone_in_stock

    reference = json.loads(
        Path(__file__).with_name("stock_reference.json").read_bytes())[style]
    if reference["sha256"] != digest:
        raise ValueError("Wrong original for stock scale")
    length, width = sorted(stock, reverse=True)
    if not all(math.isfinite(v) and v > 0 for v in (length, width, area)):
        raise ValueError("Invalid stock or region")

    from grade_bands import band_edges_mm, band_reference
    registered = band_reference(style)
    if registered["sha256"] != digest:
        raise ValueError("Wrong original for grade bands")
    fitted = largest_stone_in_stock(style, (length, width))
    edges = band_edges_mm(style, fitted["factor"])
    # The scale of the style is the size of its largest stone. The unit is
    # the length that goes with the reference's long side, so the other
    # stones of the style follow at the ratios the picture shows.
    unit = fitted["factor"] / reference["long"]
    peak_area_mm2 = unit**2 * reference["peak_area"]
    if piece_count is None:
        piece_count = max(3, math.ceil(area / unit**2))
    else:
        piece_count = max(3, int(piece_count))
    return dict(piece_count=piece_count,
                stock_mm=[length, width], unit_mm=unit,
                peak_ratio=reference["peak_area"],
                reference_long_mm=fitted["factor"],
                reference_peak_mm=[fitted["peak_long_mm"], fitted["peak_short_mm"]],
                peak_area_mm2=peak_area_mm2,
                fit_angle_deg=fitted["fit_angle_deg"],
                remaining_mm=fitted["remaining_mm"],
                reference=digest,
                grade_edges_mm=list(edges),
                target_area_share=registered["area_share"],
                reference_count_share=registered["count_share"])


def registered_density(style, area, cases):
    """The frozen G0 piece count of this style for this area.

    ``cases`` is the style's own (width, height, pieces) triple from the
    frozen G0 density table. The count follows from the area ratio, so it
    does not depend on the stock the user works with.
    """
    x, y, count = cases
    if not all(math.isfinite(v) and v > 0 for v in (x, y, area)):
        raise ValueError("Invalid density reference")
    return max(3, round(area * count / (x * y)))


def audit_scale(plan, faces):
    from planar_speed import batched_fit
    from shapely.geometry import Polygon
    length, width = plan["stock_mm"]
    areas = [Polygon(f["ring"]).area for f in faces]
    i = max(range(len(faces)), key=areas.__getitem__)
    ring = faces[i]["ring"]
    fit = batched_fit(ring[:-1], length, width, tolerance=0)
    if not fit.fits:
        raise ValueError("Largest board exceeds stock")
    return dict(plan, actual_count=len(faces), largest=faces[i]["number"],
                largest_area_mm2=areas[i], actual_peak_ratio=areas[i]*len(faces)/sum(areas),
                fit_angle_deg=fit.best_rotation_degrees,
                envelope_mm=[fit.bounding_width,fit.bounding_height],
                remaining_mm=-fit.best_violation)
