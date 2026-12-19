"""Absolute scale from the largest complete stone of one registered style.

Two things must stay apart here.

The *density* of a field is the registered G0 one: how many stones the
original picture shows for its own area. That number is a property of the
picture and it does not change with the size of the stock the user buys.
The *scale* is the size in millimetres of one stone, and that is where the
stock comes in: a stone has to be cut from the stock, so a small stock makes
the stones smaller.

Mixing the two makes the layout wrong in both directions. If the piece count
is derived from the stock area, a smaller stock produces more and smaller
stones, so the field stops looking like the picture. If the piece count comes
from the picture alone and the stones no longer fit the stock, the field
cannot be cut at all. So the density comes from the frozen G0 table and the
stock only bounds the size of one stone.
"""
from pathlib import Path
import math
import json


def plan_scale(style, digest, area, stock, piece_count=None):
    """Absolute scale of one stone, and the density of the field.

    ``piece_count`` is the density the caller wants, normally the frozen G0
    one for this style and area. It is passed in rather than derived here,
    because the stock size must never change how many stones the picture
    shows. When it is omitted the count falls back to the style's own
    density, which keeps the old behaviour for a direct call.
    """
    ref = json.loads(Path(__file__).with_name("stock_reference.json").read_bytes())[style]
    if ref["sha256"] != digest:
        raise ValueError("Wrong original for stock scale")
    length, width = sorted(stock, reverse=True)
    if not all(math.isfinite(v) and v > 0 for v in (length, width, area)):
        raise ValueError("Invalid stock or region")
    # No stretching: one length factor, the first binding side wins.
    unit = min(length/ref["long"], width/ref["short"])
    if piece_count is None:
        piece_count = max(3, math.ceil(area/unit**2))
    else:
        piece_count = max(3, int(piece_count))
    return dict(piece_count=piece_count,
                stock_mm=[length,width], unit_mm=unit, peak_ratio=ref["peak_area"],
                reference_peak_mm=[unit*ref["long"],unit*ref["short"]],
                peak_area_mm2=unit**2*ref["peak_area"], reference=digest)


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
