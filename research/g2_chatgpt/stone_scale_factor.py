"""The stone scale of a run, and the numbers that follow from it.

The stone size of a run is the unit the frozen generator works with: the
square root of the region area over the piece count.  Several thresholds in
the frozen rule chain are absolute millimetres, and they were calibrated
against the stone size of the frozen G0 density:

  * the registered seam rule's straight-run floor and minimum stone width,
  * the frozen grading rule's minimum effective width,
  * the frozen seam shapes' transition reach.

Those numbers describe the stone size they were measured on.  A run whose
stones are larger must be measured with its own numbers, or it fails the
gates for a reason that has nothing to do with its shape.

The reference size is the stone size of the frozen G0 density table, which
is the size the accepted G0 samples were produced at.  It is checked against
the accepted 120 m2 sample: the G0 density table gives a unit of 397.4 mm
for style A, and the accepted sample measures 397 mm.
"""
from __future__ import annotations

import math


def reference_unit(style):
    """The stone size of the frozen G0 density of this style.

    The frozen G0 density table states the field size and the piece count
    of every style.  The stone size that follows from them is the size the
    registered thresholds were calibrated against, and it does not depend on
    the field the user draws: the density scales the count with the area, so
    the stone size stays the same.
    """
    from g0_execution_plan import _load_style_cases
    width, height, pieces = _load_style_cases()[style]
    if not pieces or width <= 0 or height <= 0:
        raise ValueError("Frozen G0 density is not readable")
    return math.sqrt(width * height / pieces)


def scale_factor(style, unit_mm):
    """How much larger the stones of this run are than the reference ones.

    A factor of one means the run uses the stone size the registered
    thresholds were calibrated for, so the thresholds stay as they are.
    """
    reference = reference_unit(style)
    if reference <= 0 or unit_mm <= 0:
        raise ValueError("Invalid stone scale")
    return float(unit_mm) / reference


def scaled_thresholds(rules, factor):
    """The registered seam thresholds, in the stone scale of this run.

    Only the thresholds in absolute millimetres change.  The ratios stay as
    they are: they already describe the shape of a seam rather than its
    size.
    """
    scaled = dict(rules)
    for key in ("long_straight_min_mm", "min_stone_width_mm"):
        if key in scaled and scaled[key]:
            scaled[key] = float(scaled[key]) * factor
    return scaled


def scaled_corner_window(factor, default_mm=140.0):
    """The semantic corner merge window, in the stone scale of this run."""
    return float(default_mm) * factor


def scaled_minimum_width(factor, default_mm=200.0):
    """The minimum effective stone width, in the stone scale of this run.

    The frozen grading rule states the narrowest stone a plan may contain.
    That width belongs to the stone size the rule was calibrated for, so it
    follows the stones of the run.
    """
    return float(default_mm) * factor


def scaled_reach(factor, reach_mm=48.0):
    """The reach of a seam transition, in the stone scale of this run.

    The frozen seam shapes give a transition a reach of a fixed number of
    millimetres.  A reach of a fixed length covers a small share of a long
    seam, so the transition reads as a sharp corner rather than a shoulder.
    A corner that sharp crosses the neighbouring edges of the owner stone,
    and the stone cannot be built from it.
    """
    return float(reach_mm) * factor
