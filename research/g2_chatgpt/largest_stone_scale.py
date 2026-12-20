"""The largest stone of a style, and the size it may be cut at.

The user sizes the stock so that the largest stone of the chosen style can
be cut from it. The stock therefore decides one number: the size of the
largest stone. Every other stone follows from it, because the style's own
size ratios are a property of the original picture and do not change with
the size.

The largest stone is measured from the registered original, so it can be
rotated into the stock. The engine fits a stone into the stock by rotating
it, so the size that counts is the one that fits at the best angle, not the
one that fits square to the stock.
"""
from pathlib import Path
import json

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
RECORDS = ROOT / "development" / "records"
G0_FIVE = RECORDS / "G0-FIVE-JUNCTIONS"
PROFILES = G0_FIVE / "profiles.json"
REFERENCE = RECORDS / "G0-CURVE-SUPPORT"


def _paths():
    """Put the frozen directories on the path the engine itself uses."""
    import sys
    for extra in (RECORDS / "G0-LIVE-REGION", RECORDS / "G0-FIVE-JUNCTIONS",
                  RECORDS / "AB-VISUAL-RESTORE", RECORDS / "G0-BOUNDARY-PROTOTYPE"):
        if str(extra) not in sys.path:
            sys.path.insert(0, str(extra))


def largest_stone_points(style):
    """The outline of the largest complete stone of the registered original.

    The points come back in the original's own units, so the shape is what
    the picture shows and not a rectangle that happens to fit it.
    """
    _paths()
    from fit import source
    from PIL import Image
    import scipy.ndimage as ndimage

    path, digest = source(style)
    if digest != json.loads(PROFILES.read_bytes())[style]["sha256"]:
        raise ValueError("Wrong original for the largest stone")
    gray = np.asarray(Image.open(path).convert("L"))
    labels, _ = ndimage.label(gray > 140)
    labels[np.bincount(labels.ravel())[labels] < gray.size * .0005] = 0
    index = ndimage.distance_transform_edt(labels == 0, return_indices=True,
                                           return_distances=False)
    ids = labels[tuple(index)]
    border = set(np.r_[ids[0], ids[-1], ids[:, 0], ids[:, -1]])
    areas = np.bincount(ids.ravel())
    full = sorted(set(np.flatnonzero(areas)) - border)
    if not full:
        raise ValueError("No complete stone found in the original")
    largest = max(full, key=lambda i: areas[i])
    # The convex hull carries the shape. The stone is cut from the stock by
    # its outline, and the hull is what that outline reaches, so the hull is
    # enough to fit and it is a few dozen points rather than thousands.
    from shapely.geometry import MultiPoint
    hull = MultiPoint(np.argwhere(ids == largest).astype(float)).convex_hull
    return np.asarray(hull.exterior.coords)[:-1], digest


def _scaled(points, long, short):
    """The outline scaled to the size the reference describes.

    The reference stores the sides of the largest stone relative to the
    average stone, so it carries the shape's proportions and not its size.
    The outline from the picture carries the size in pixels. The two are
    put together by scaling the outline to the reference's long side and
    then to the reference's ratio, so the shape that comes back is the one
    the picture shows.
    """
    from shapely.geometry import MultiPoint
    hull = MultiPoint(points).minimum_rotated_rectangle
    sides = np.linalg.norm(np.diff(hull.exterior.coords, axis=0), axis=1)
    current_long = float(max(sides))
    current_short = float(min(sides))
    if current_long <= 0 or current_short <= 0:
        raise ValueError("Degenerate stone outline")
    # First bring the outline to the reference long side, then correct its
    # ratio to the reference one. The shape itself is not changed.
    scaled = points * (long / current_long)
    correction = (short / long) * (current_long / current_short)
    return scaled, correction


def largest_stone_in_stock(style, stock):
    """The largest stone of the style, at the size the stock allows.

    The stone is rotated into the stock the way the engine fits a stone
    when it checks the size limits, so the size that comes back is one the
    stone can actually be cut at.
    """
    _paths()
    from stock_fit_continuous import exact_stock_fit

    points, digest = largest_stone_points(style)
    reference = json.loads(
        (Path(__file__).with_name("stock_reference.json")).read_bytes())[style]
    if reference["sha256"] != digest:
        raise ValueError("Wrong original for the largest stone")

    length, width = sorted(stock, reverse=True)
    if not (length > 0 and width > 0):
        raise ValueError("Invalid stock")

    # The outline from the picture is the real shape, in pixels. Its own
    # minimum rotated rectangle gives the proportions, which the reference
    # confirms. Only the size is still open, and the stock decides it.
    from shapely.geometry import MultiPoint
    hull = MultiPoint(points).minimum_rotated_rectangle
    sides = np.linalg.norm(np.diff(hull.exterior.coords, axis=0), axis=1)
    shape_long = float(max(sides))
    shape_short = float(min(sides))
    if shape_long <= 0 or shape_short <= 0:
        raise ValueError("Degenerate stone outline")
    ratio = reference["long"] / reference["short"]
    if abs(shape_long / shape_short - ratio) > 0.02:
        raise ValueError("The outline does not match the registered reference")

    # The stone is scaled about its own centre, so the shape keeps its
    # proportions and only its size changes. The outline is first brought
    # to the unit of the stock, so the fit is measured in millimetres.
    centre = points.mean(axis=0)
    normalised = (points - centre) / shape_long + 0.5

    def at(factor):
        return normalised * factor

    lo, hi = 1e-6, max(length, width) * 2.0
    best = None
    for _ in range(60):
        mid = (lo + hi) / 2
        trial = at(mid)
        fit = exact_stock_fit(trial.tolist(), length, width, tolerance=0)
        if fit.fits:
            best = (mid, fit)
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-7:
            break
    if best is None:
        raise ValueError("The largest stone does not fit the stock")
    factor, fit = best
    return dict(stock_mm=[length, width],
                factor=factor,
                peak_long_mm=float(fit.bounding_width),
                peak_short_mm=float(fit.bounding_height),
                fit_angle_deg=float(fit.best_rotation_degrees),
                remaining_mm=float(-fit.best_violation),
                reference=digest)
