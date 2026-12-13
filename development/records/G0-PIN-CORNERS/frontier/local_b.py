"""Budget G011's turns with fixed interfaces and minimum-turn free spans."""

from collections import Counter
import json
from math import atan2, degrees, hypot
import sys
from time import monotonic

import numpy as np
from shapely.geometry import LineString, Polygon

from construct_seam import HERE, decode
from place_pins import check_b


def heading(a, b):
    return degrees(atan2(b[1] - a[1], b[0] - a[0]))


def turn(incoming, outgoing):
    return (outgoing - incoming + 180) % 360 - 180


def straight_free(domain, archived, seams):
    a, b, c = [list(next(line for pair, line in seams if pair == {'G011', name}).coords)
               for name in ('G008', 'G009', 'G012')]
    assert b[-1] == c[0]
    rim, = [line for pair, line in seams if pair == {'G011'}]
    right_tangent = np.subtract(c[-1], c[-2])
    foot = np.subtract(c[-1], right_tangent * c[-1][1] / right_tangent[1])
    foot_right = float(foot[0]), float(domain.bounds[1])
    old_left = min(rim.coords[0][0], rim.coords[-1][0])
    x_min = domain.bounds[0] + 200

    def polygon_at(x):
        return Polygon([(x, domain.bounds[1]), *a, *b, *c[1:], foot_right])

    # The left foot contributes linearly to area. Preserve the earlier
    # candidate's physical area without curving the left or top free span.
    target = archived['G011'].area
    low_area, high_area = polygon_at(x_min).area, polygon_at(old_left).area
    proposed = old_left + (x_min - old_left) * (target - high_area) / (low_area - high_area)
    x = max(x_min, min(old_left, proposed))
    left_foot = (x, domain.bounds[1])
    bridge = heading(a[-1], b[0])
    points = {'left_G008': (heading(left_foot, a[0]), heading(a[0], a[1])),
              'G008_top': (heading(a[-2], a[-1]), bridge),
              'top_G009': (bridge, heading(b[0], b[1])),
              'G009_G012': (heading(b[-2], b[-1]), heading(c[0], c[1])),
              'G012_right': (heading(c[-2], c[-1]), heading(c[-1], foot_right))}
    joins = {key: {'incoming_deg': u, 'outgoing_deg': v, 'signed_turn_degrees': turn(u, v)}
             for key, (u, v) in points.items()}
    return polygon_at(x), {'left_rim_mm': left_foot, 'right_rim_mm': foot_right,
                           'target_area_mm2': target, 'join_turns': joins,
                           'free_segments_wkb': [LineString(line).wkb_hex for line in
                                                 ((left_foot, a[0]), (a[-1], b[0]), (c[-1], foot_right))]}, True


def main():
    sys.path.insert(0, sys.argv[1])
    from natural_stone_studio.core import semantic_geometry
    from natural_stone_studio.core.grading import GradeClassifier

    start = monotonic()
    grader = GradeClassifier()
    minimum_piece_area = min(band.min_length_mm * band.min_effective_width_mm for band in grader.config.bands)
    reference = json.loads((HERE / 'B-locked-free-side.json').read_bytes())
    previous = reference['G011']
    b = check_b(grader.classify, minimum_piece_area, semantic_geometry, builder=straight_free)
    if 'layout' not in b:
        raise ValueError(f'No valid partition from the fixed construction: {b["failures"]}')
    assert b['B_wkb_sha256'] == previous['B_wkb_sha256']
    assert b['locked_neighbours'] == previous['locked_neighbours']
    old = [loc for loc in previous['provisional_P_turns'] if not loc['locked_seam']]
    new = [loc for loc in b['provisional_P_turns'] if not loc['locked_seam']]
    disappearing = [loc for loc in old if all(
        hypot(loc['point_mm'][0] - other['point_mm'][0], loc['point_mm'][1] - other['point_mm'][1]) > .001
        for other in new)]
    b['nonfixed_peaks_moved_or_disappeared'] = disappearing
    b['counted_peaks_by_lock'] = dict(Counter('fixed_seam' if row['locked_seam'] else 'other'
                                             for row in b['provisional_P_turns']))

    # Report the area that can legally contribute to P, M, S even in a draft.
    # The missing region is kept out of any eligible numerator.
    qualified_areas = dict.fromkeys(('P', 'M', 'S'), 0.0)
    partition = {key: decode(wkb) for key, wkb in b['layout'].items()}
    unqualified = []
    for key, stone in partition.items():
        if stone.geom_type != 'Polygon' or stone.is_empty or stone.interiors:
            unqualified.append(key)
            continue
        measured = grader.classify(key, stone)
        if measured.valid and 5 <= measured.measure.effective_edge_count <= 8:
            qualified_areas[measured.grade.value] += stone.area
        else:
            unqualified.append(key)
    b.update(qualified_draft_areas_mm2=qualified_areas, unqualified_draft_ids=unqualified)
    result = {'previous_effective_edges': previous['P_measure']['effective_edge_count'], 'G011': b,
              'elapsed_s': monotonic() - start}
    (HERE / 'B-local-joints.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(b['P_measure']['effective_edge_count'], b['P_measure']['major_length_mm'], b['failures'])


if __name__ == '__main__':
    main()
