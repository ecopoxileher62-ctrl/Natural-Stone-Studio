"""Locate protected turns and exercise one tangent-led G011 construction."""

from hashlib import sha256
import json
import sys
from time import monotonic

import numpy as np
from shapely.geometry import Point, Polygon
from shapely.geometry.polygon import orient

from construct_seam import HERE, LENGTH_EPS, decode
from audit import BASE, FIXTURE, PINS, read_git
from place_pins import check_b
from shared_curve import fit


def get_seams(sample):
    return [({use['stone_id'] for use in row['uses']}, decode(row['geometry']))
            for row in sample['topology']['seams'].values()]


def describe_groups(sample, semantic):
    past = json.loads((HERE.parent / 'corners.json').read_bytes())
    trials = {}
    seams = get_seams(sample)
    locked = json.loads((HERE.parent / 'pin-lock.json').read_bytes())['wkb_sha256']
    for key in PINS:
        assert sha256(bytes.fromhex(sample['stones'][key])).hexdigest() == locked[key]
    for key, row in past.items():
        shape = orient(decode(sample['stones'][key]), sign=1)
        ring = semantic._collapse_collinear(semantic._clean_ring(shape.exterior.coords))
        turns, _ = semantic._vertex_turns(ring)
        by_point = {points: (index, turn) for index, (_, turn, points) in enumerate(turns)}
        output = []
        for group in row['counted_turns']:
            members = group['constituent_turns']
            angles = [member['turn_deg'] for member in members]
            points = np.array([member['point_mm'] for member in members])
            indexes = [by_point[tuple(point)][0] for point in points]
            between = []
            index = indexes[0]
            while index != indexes[-1]:
                between.append(turns[index][1])
                index = (index + 1) % len(turns)
            between.append(turns[index][1])
            matches = [sorted(pair) for pair, line in seams if key in pair and len(pair) == 2
                       and all(line.distance(Point(point)) <= LENGTH_EPS for point in points)]
            sample_owner_sets = [[sorted(pair) for pair, line in seams
                                  if key in pair and line.distance(Point(point)) <= LENGTH_EPS]
                                 for point in points]
            peak_share = max(angles) / sum(angles)
            finding = 'mixed_or_sparse_turns'
            fitted = None
            if len(members) == 1:
                index = indexes[0]
                finding = 'owner_junction_at_single_turn' if len(sample_owner_sets[0]) > 1 else 'single_vertex_turn'
                isolated_triplet = [ring[index - 1], ring[index], ring[(index + 1) % len(ring)]]
            else:
                isolated_triplet = None
            # A complete, same-owner and sign-consistent chain has stronger
            # evidence than a coincidental small angle at an isolated sample.
            if len(members) >= 5 and len(matches) == 1 and all(turn > 0 for turn in between):
                finding = 'distributed_same_owner_bend'
                fitted = fit(points)
            output.append({'index': len(output) + 1, 'finding': finding, 'members': members,
                           'span_mm': group['arc_span_mm'], 'peak_share': peak_share,
                           'turn_deg': sum(angles), 'max_vertex_turn_deg': max(angles),
                           'full_group_seams': matches, 'owner_sets_by_vertex': sample_owner_sets,
                           'signed_turns_through_group_deg': between,
                           'single_vertex_triplet_mm': isolated_triplet, 'curve_fit': fitted})
        trials[key] = {'current_effective_edges': semantic.semantic_edge_count(shape), 'groups': output,
                       'mixed_groups': [g['index'] for g in output if g['finding'] == 'mixed_or_sparse_turns']}
    return trials


def cubic(p0, v0, p1, v1):
    t = np.linspace(0, 1, 33)[:, None]
    return ((1 - t)**3 * p0 + 3 * t * (1 - t)**2 * (p0 + v0)
            + 3 * t**2 * (1 - t) * (p1 - v1) + t**3 * p1).tolist()


def tangent_construct(domain, archived, seams, *, free_side=False):
    """Preserve endpoint tangents; restore area by solving for one rim foot."""
    left, top, right = [np.asarray(next(line for pair, line in seams if pair == {'G011', key}).coords)
                        for key in ('G008', 'G009', 'G012')]
    assert np.array_equal(top[-1], right[0])
    initial_rim, = [line for pair, line in seams if pair == {'G011'}]
    old_start, old_end = map(np.array, sorted((initial_rim.coords[0], initial_rim.coords[-1])))
    directions = (left[1] - left[0], left[-1] - left[-2], top[1] - top[0], right[-1] - right[-2])
    a, b, c, d = (v / np.linalg.norm(v) for v in directions)
    # Meet the right fixed seam without adding a corner. Its downward tangent
    # determines the only straight intersection with the zero-y rim.
    foot_right = right[-1] - d * (right[-1, 1] / d[1])
    foot_right[1] = old_end[1]
    # Use one span with identical tangent directions at both protected ends.
    # Tangent lengths use the adjacent sampled runs, capped by one chord third.
    span = np.linalg.norm(left[-1] - top[0]) / 3
    if free_side:
        # Leave the junctions towards available space. The bridge advances
        # monotonically in x with a small inward sag; it never doubles back
        # through the G008 side as the fully tangent construction can.
        p0, p1 = left[-1], top[0]
        direction = (p1 - p0) / 3
        inward = np.array([0.0, -18.0])
        bridge = cubic(p0, direction + inward, p1, direction - inward)
    else:
        bridge = cubic(left[-1], b * min(span, np.linalg.norm(directions[1])),
                       top[0], c * min(span, np.linalg.norm(directions[2])))
    touch = a * min(left[0, 1] / 3, np.linalg.norm(directions[0]))

    def polygon_at(x):
        start = np.array([x, old_start[1]])
        guide = np.array([0., left[0, 1] / 3])
        end_direction = guide if free_side else touch
        left_span = cubic(start, guide, left[0], end_direction)
        return Polygon(left_span[:-1] + left.tolist() + bridge[1:-1]
                       + top.tolist() + right[1:].tolist() + [foot_right.tolist()])

    # Area changes linearly when only the left rim foot and first control are
    # translated parallel to the rim. Respect a full minimum-width reserve.
    minimum = domain.bounds[0] + 200
    maximum = float(old_start[0])
    old_area = archived['G011'].area
    low_area, high_area = polygon_at(minimum).area, polygon_at(maximum).area
    desired = maximum + (old_area - high_area) * (minimum - maximum) / (low_area - high_area)
    x = max(minimum, min(maximum, desired))
    result = polygon_at(x)
    return result, {'area_target_mm2': old_area, 'achieved_mm2': result.area, 'left_foot_mm': x,
                    'right_foot_mm': foot_right.tolist(), 'left_foot_unconstrained_mm': desired,
                    'reserved_outer_width_mm': 200, 'tangent_vectors': [v.tolist() for v in (a, b, c, d)]}, True


def main():
    sys.path.insert(0, sys.argv[1])
    from natural_stone_studio.core import semantic_geometry
    from natural_stone_studio.core.grading import GradeClassifier

    start = monotonic()
    grader = GradeClassifier()
    minimum_piece_area = min(band.min_length_mm * band.min_effective_width_mm for band in grader.config.bands)
    sample = read_git(BASE, FIXTURE)
    turns = describe_groups(sample, semantic_geometry)
    free_side = '--free-side' in sys.argv[2:]

    def build(domain, archived, seams):
        return tangent_construct(domain, archived, seams, free_side=free_side)

    b = check_b(grader.classify, minimum_piece_area, semantic_geometry, builder=build)
    out = {'locked_turns': turns, 'G011': b, 'free_side': free_side, 'elapsed_s': monotonic() - start}
    name = 'B-locked-free-side.json' if free_side else 'B-locked-turns.json'
    (HERE / name).write_text(json.dumps(out, indent=2) + '\n', encoding='utf-8', newline='\n')
    for stone, result in turns.items():
        print(stone, result['current_effective_edges'], [g['index'] for g in result['groups'] if g['curve_fit']])
    print('G011', b['failures'], (b.get('P_measure') or {}).get('effective_edge_count'))


if __name__ == '__main__':
    main()
