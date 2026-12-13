"""Repartition at most two direct neighbours of the saved A remainder."""

from itertools import combinations
import json
import sys
from time import monotonic

from shapely.ops import unary_union

from fill_a import BudgetReached, GRADES, Planner, audit_layout
from construct_seam import AREA_EPS, DOMAIN, HERE, LENGTH_EPS, components, decode, focus_profile
from admission import BANDS, area_constraints


LOCKED = {'P1', 'M1', 'S1'}
SPLITS = 6000


def ranked_neighbours(stones, open_region):
    available = {}
    for key, stone in stones.items():
        contact = open_region.boundary.intersection(stone.boundary.buffer(LENGTH_EPS)).length
        if key not in LOCKED and contact > 200 * LENGTH_EPS:
            available[key] = contact
    ranked = []
    for count in (1, 2):
        choices = []
        for released in combinations(available, count):
            frozen = {k: v for k, v in stones.items() if k not in released}
            free = DOMAIN.difference(unary_union(list(frozen.values())))
            parts = components(free)
            if len(parts) != 1:
                continue
            free, = parts
            wide = free.buffer(-100, quad_segs=3).buffer(100, quad_segs=3)
            score = free.area / free.convex_hull.area + wide.area / free.area
            choices.append((score, released, frozen, free))
        if choices:
            ranked.append(max(choices, key=lambda row: row[0]))
    return ranked, available


def grade_targets(stones, region, released):
    fixed = {grade: sum(g.area for key, g in stones.items() if key.startswith(grade)) for grade in GRADES}
    p = min(max(0, .35 * DOMAIN.area - fixed['P']), BANDS['P'][1] * DOMAIN.area - fixed['P'])
    s = max(0, .115 * DOMAIN.area - fixed['S'])
    m = region.area - p - s
    p_count = int(bool(p > AREA_EPS))
    m_count = max(1, round(m / 430_000))
    s_count = max(1, round(s / 110_000))
    counts = (p_count, m_count, s_count)
    targets = (p / p_count if p_count else 0, m / m_count, s / s_count)
    budget = area_constraints({grade: fixed[grade] + target * count
                               for grade, target, count in zip(GRADES, targets, counts)}, 0, DOMAIN.area)
    assert not budget['failures'], (released, budget)
    return fixed, counts, targets


def match(stones, free, classify, aspect, released, budget_seconds, limit):
    planned, counts, targets = grade_targets(stones, free, released)
    planner = Planner(classify, targets, aspect, max_splits=limit, max_seconds=budget_seconds)
    try:
        selected = planner.spread_search(free, counts)
        stop = 'completed' if selected else 'candidate_tree_exhausted'
    except BudgetReached:
        selected, stop = None, 'bound_reached'
    assembled = dict(stones)
    allocated = dict(planned)
    for i, (grade, shape) in enumerate(selected or planner.best, 1):
        assembled[f'{grade}-REPAIR-{i:02}'] = shape
        allocated[grade] += shape.area
    remaining = DOMAIN.difference(unary_union(list(assembled.values())))
    result = {'released': released, 'elapsed_s': monotonic() - planner.started, 'stop': stop,
              'split_trials': planner.splits, 'planned_counts': dict(zip(GRADES, counts)),
              'planned_unit_area_mm2': dict(zip(GRADES, targets)), 'partial_count': len(assembled),
              'region_mm2': free.area, 'uncovered_mm2': remaining.area, 'remainder': remaining.wkb_hex,
              'budget': area_constraints(allocated, remaining.area, DOMAIN.area),
              'layout': {key: shape.wkb_hex for key, shape in assembled.items()}}
    if selected:
        result['audit'] = audit_layout(assembled)
    return result


def main():
    sys.path.insert(0, sys.argv[1])
    from natural_stone_studio.core.grading import GradeClassifier

    run_start = monotonic()
    previous = json.loads((HERE / 'A-fixed-fill.json').read_bytes())
    stones = {key: decode(value) for key, value in previous['geometry'].items()}
    original, = components(decode(previous['remaining']))
    digest, aspect = focus_profile('A')
    ranked, contacts = ranked_neighbours(stones, original)
    rows = []
    for score, released, frozen, free in ranked:
        elapsed = monotonic() - run_start
        if elapsed >= 40:
            break
        row = match(frozen, free, GradeClassifier().classify, aspect, released,
                    min(20, 40 - elapsed), SPLITS // 2)
        assert all(row['layout'][key] == previous['geometry'][key] for key in LOCKED)
        assert set(previous['geometry']) - set(row['layout']) == set(released)
        rows.append({'region_score': score, **row})
        print(released, row['stop'], row['split_trials'], round(row['uncovered_mm2'], 3))
    result = {'reference_sha256': digest, 'original_uncovered_mm2': original.area,
              'locked': sorted(LOCKED), 'adjacent_contact_mm': contacts, 'trials': rows}
    (HERE / 'A-local-rollback.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
