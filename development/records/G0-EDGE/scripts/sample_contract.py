"""Area arguments and qualified grade accounting for sample diagnostics."""

import argparse
from math import isfinite
from pathlib import Path


AREA_BANDS = {'P': (.30, .40), 'M': (.45, .55), 'S': (.10, .20)}


def parse_run_args(argv=None):
    parser = argparse.ArgumentParser(description='Generate and audit one reference layout sample.')
    parser.add_argument('candidate_root', type=Path)
    parser.add_argument('repository_root', type=Path)
    parser.add_argument('style', choices=('A', 'B'))
    parser.add_argument('legacy_square_side_mm', type=float, nargs='?', help='Replay an old square run explicitly.')
    parser.add_argument('output', type=Path)
    parser.add_argument('--dimensions-mm', type=float, nargs=2, metavar=('WIDTH', 'HEIGHT'))
    args = parser.parse_args(argv)
    if args.dimensions_mm is not None and args.legacy_square_side_mm is not None:
        parser.error('supply either a legacy square side or two dimensions')
    if args.legacy_square_side_mm is not None:
        args.dimensions_mm = (args.legacy_square_side_mm,) * 2
    elif args.dimensions_mm is None:
        args.dimensions_mm = (12_000.0, 10_000.0)
    else:
        args.dimensions_mm = tuple(args.dimensions_mm)
    if not all(isfinite(value) and value > 0 for value in args.dimensions_mm):
        parser.error('sample dimensions must be finite and positive')
    return args


def grade_areas(boundary, stones, classify):
    """Use full domain area and count only qualified stones in P/M/S."""
    if boundary.area <= 0:
        raise ValueError('sample boundary must have positive area')
    qualified = dict.fromkeys(AREA_BANDS, 0.0)
    unqualified = 0.0
    reasons = {}
    for key, stone in stones.items():
        result = classify(key, stone)
        if result.valid and result.grade is not None:
            qualified[result.grade.value] += stone.area
        else:
            unqualified += stone.area
            reasons[key] = list(result.reasons)
    ratios = {grade: area / boundary.area for grade, area in qualified.items()}
    return {
        'area_ratio': ratios,
        'area_ratio_unqualified': unqualified / boundary.area,
        'area_ratio_denominator_mm2': boundary.area,
        'area_ratio_within_v2_tolerance': {
            grade: low <= ratios[grade] <= high for grade, (low, high) in AREA_BANDS.items()
        },
        'unqualified_stone_reasons': reasons,
    }
