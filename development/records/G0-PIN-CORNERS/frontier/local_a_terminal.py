"""Check an explicit two-small, one-medium allocation in the terminal A gap."""

from collections import Counter
import json
from math import atan2, hypot, pi
import sys
from time import monotonic

from shapely.ops import unary_union

from fill_a import audit_layout, cut_at_fraction
from construct_seam import DOMAIN, HERE, components, decode
from admission import BANDS, area_constraints, eligibility


def directions(region):
    points = list(region.minimum_rotated_rectangle.exterior.coords)
    a, b = max(zip(points, points[1:]), key=lambda ab: hypot(ab[1][0] - ab[0][0], ab[1][1] - ab[0][1]))
    angle = atan2(b[1] - a[1], b[0] - a[0])
    return tuple(angle + facing + relative for facing in (0, pi)
                 for relative in (-pi / 6, 0, pi / 6, pi / 2))


def terminal_plan(region, areas, classify):
    started = monotonic()
    failure_counts = Counter()
    candidates = []
    trials = 0
    choices = (.082, .10, .115, .13)
    best = ()

    def small_cuts(shape, grade_areas):
        nonlocal trials
        for angle in directions(shape):
            for target in choices:
                if trials >= 350 or monotonic() - started >= 18:
                    return
                trials += 1
                parts = cut_at_fraction(shape, shape.centroid, angle, target * 1_000_000 / shape.area)
                if parts is None:
                    failure_counts['CUT_DID_NOT_CREATE_TWO_REGIONS'] += 1
                    continue
                small, rest = parts
                grade, errors = eligibility('S-terminal', small, classify)
                if grade != 'S' or errors:
                    failure_counts.update(errors or [f'CUT_GRADE_{grade}'])
                    continue
                new = {**grade_areas, 'S': grade_areas['S'] + small.area}
                budget = area_constraints(new, rest.area, DOMAIN.area)
                if budget['failures']:
                    failure_counts.update(budget['failures'])
                    continue
                yield small, rest, new

    for first, intermediate, allocated in small_cuts(region, areas):
        candidates.append((first, intermediate, allocated))
        if not best or first.area > best[0].area:
            best = (first,)
    for first, intermediate, allocated in sorted(candidates, key=lambda row: -row[0].area):
        for second, remainder, allocation in small_cuts(intermediate, allocated):
            if first.area + second.area > sum(piece.area for piece in best):
                best = (first, second)
            grade, errors = eligibility('M-terminal', remainder, classify)
            if grade != 'M' or errors:
                failure_counts.update(errors or [f'LAST_GRADE_{grade}'])
                continue
            final = {**allocation, 'M': allocation['M'] + remainder.area}
            budget = area_constraints(final, 0, DOMAIN.area)
            if budget['failures']:
                failure_counts.update(budget['failures'])
                continue
            return (first, second, remainder), trials, len(candidates), dict(failure_counts), False
    return best, trials, len(candidates), dict(failure_counts), True


def main():
    sys.path.insert(0, sys.argv[1])
    from natural_stone_studio.core.grading import GradeClassifier

    run = json.loads((HERE / 'A-local-neck.json').read_bytes())
    shapes = {key: decode(wkb) for key, wkb in run['layout'].items()}
    untouched = dict(shapes)
    free, = components(decode(run['remaining']))
    areas = {g: sum(s.area for key, s in shapes.items() if key.startswith(g)) for g in BANDS}
    start = monotonic()
    pieces, trials, first_candidates, reasons, unfinished = terminal_plan(free, areas, GradeClassifier().classify)
    for i, (grade, piece) in enumerate(zip(('S', 'S', 'M'), pieces), 1):
        shapes[f'{grade}-TERMINAL-{i:02}'] = piece
    rest = DOMAIN.difference(unary_union(list(shapes.values())))
    assert all(shapes[key].wkb_hex == run['layout'][key] for key in untouched)
    summary = {'finished': not unfinished, 'trials': trials, 'eligible_first_small_options': first_candidates,
               'elapsed_s': monotonic() - start, 'rejection_counts': reasons, 'remaining_mm2': rest.area,
               'layout': {key: shape.wkb_hex for key, shape in shapes.items()}, 'remaining': rest.wkb_hex}
    if not unfinished:
        summary['audit'] = audit_layout(shapes)
    (HERE / 'A-local-terminal.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(summary['finished'], trials, first_candidates, round(rest.area, 3), reasons)


if __name__ == '__main__':
    main()
