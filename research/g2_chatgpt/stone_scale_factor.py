"""The stone scale of a run, and the numbers that follow from it.

The stone size of a run is the unit the frozen generator works with: the
square root of the region area over the piece count.  Several parts of the
frozen rule chain measure absolute millimetres, and they were calibrated
against the stone size of the frozen G0 density:

  * the frozen seam shapes' transition reach,
  * the frozen corner rule's merge window.

Those two describe the shape of a seam and of a stone, so they follow the
size of the stones and the layout keeps the look it had at the reference
stone size.

The registered seam thresholds are a different matter.  They are the
acceptance criterion, not a description of a shape: the straight-run limit
is the larger of an absolute floor and a share of the seam, so raising the
floor raises the limit and lets the same seam through.  The registered
threshold is therefore used as it stands.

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
    registered rules were calibrated against, and it does not depend on the
    field the user draws: the density scales the count with the area, so the
    stone size stays the same.
    """
    from g0_execution_plan import _load_style_cases
    width, height, pieces = _load_style_cases()[style]
    if not pieces or width <= 0 or height <= 0:
        raise ValueError("Frozen G0 density is not readable")
    return math.sqrt(width * height / pieces)


def scale_factor(style, unit_mm):
    """How much larger the stones of this run are than the reference ones.

    A factor of one means the run uses the stone size the registered rules
    were calibrated for, so they stay as they are.
    """
    reference = reference_unit(style)
    if reference <= 0 or unit_mm <= 0:
        raise ValueError("Invalid stone scale")
    return float(unit_mm) / reference


def registered_thresholds(rules):
    """The registered seam thresholds, unchanged.

    The straight-run limit is the larger of an absolute floor and a share of
    the seam.  Scaling the floor scales the limit, so a seam that the
    registered rule refuses would be let through.  The acceptance criterion
    is therefore used as it stands, and the layout has to meet it.
    """
    return dict(rules)


def scaled_corner_window(factor, default_mm=140.0):
    """The semantic corner merge window, in the stone scale of this run.

    The frozen corner rule keeps the convex turns that lie within one merge
    window of the ring together, and a group becomes a corner when its
    accumulated turn reaches the threshold.  The window is an absolute
    length, so on a stone that is twice as large it covers half as much of
    the ring and the same curve is split into more corners.  A layout that
    only changed size would then leave the five-to-eight edge range, and the
    gate would refuse it for a reason that has nothing to do with its
    shape.
    """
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
