"""Absolute scale from the largest complete stone of one registered style."""
from pathlib import Path
import math
import json


def plan_scale(style, digest, area, stock):
    ref = json.loads(Path(__file__).with_name("stock_reference.json").read_bytes())[style]
    if ref["sha256"] != digest:
        raise ValueError("Wrong original for stock scale")
    length, width = sorted(stock, reverse=True)
    if not all(math.isfinite(v) and v > 0 for v in (length, width, area)):
        raise ValueError("Invalid stock or region")
    # No stretching: one length factor, the first binding side wins.
    unit = min(length/ref["long"], width/ref["short"])
    return dict(piece_count=max(3, math.ceil(area/unit**2)),
                stock_mm=[length,width], unit_mm=unit, peak_ratio=ref["peak_area"],
                reference_peak_mm=[unit*ref["long"],unit*ref["short"]],
                peak_area_mm2=unit**2*ref["peak_area"], reference=digest)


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
                largest_area_mm2=areas[i], actual_peak_ratio=areas[i]*len(areas)/sum(areas),
                fit_angle_deg=fit.best_rotation_degrees,
                envelope_mm=[fit.bounding_width,fit.bounding_height],
                remaining_mm=-fit.best_violation)
