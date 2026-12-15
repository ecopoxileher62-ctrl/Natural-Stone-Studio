"""Use boundary-to-boundary cuts across the A remainder's actual narrow arms."""

from itertools import combinations
import json
from math import hypot
import sys
from time import monotonic

from shapely.geometry import LineString, Point
from shapely.ops import split, unary_union

from fill_a import audit_layout
from construct_seam import AREA_EPS, DOMAIN, HERE, LENGTH_EPS, components, decode, focus_profile
from admission import BANDS, area_constraints, eligibility


RELEASED = ('P4', 'M8')
MAX_TRIALS = 3000
MAX_SECONDS = 37


def cut_line(a, b, sag):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = hypot(dx, dy)
    # Extend along the actual endpoint secants to pass through the exterior.
    points = [(a[0] + dx * t - dy * sag * 4 * t * (1 - t) / length,
               a[1] + dy * t + dx * sag * 4 * t * (1 - t) / length)
              for t in (i / 12 for i in range(13))]
    p, q = points[0], points[1]
    r, s = points[-2], points[-1]
    return LineString([(p[0] + .01 * (p[0] - q[0]), p[1] + .01 * (p[1] - q[1])),
                       *points, (s[0] + .01 * (s[0] - r[0]), s[1] + .01 * (s[1] - r[1]))])


def boundary_choices(region):
    ring = region.exterior
    count = max(12, min(42, round(ring.length / 210)))
    anchors = [ring.interpolate(i / count, normalized=True).coords[0] for i in range(count)]
    candidates = []
    for a, b in combinations(anchors, 2):
        length = hypot(b[0] - a[0], b[1] - a[1])
        # Very small searches near one boundary sampled interval tend to
        # reserve less than one usable stone.
        if not 135 <= length <= 1250:
            continue
        midpoint = Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if region.contains(midpoint):
            candidates.append((length, a, b))
    return sorted(candidates)


class NeckPlanner:
    def __init__(self, classify):
        self.classify = classify
        self.splits = 0
        self.started = monotonic()
        self.best = []
        self.best_area = 0.0
        self.passing_ear_count = 0

    def exhausted(self):
        return self.splits >= MAX_TRIALS or monotonic() - self.started > MAX_SECONDS

    def plan(self, region, used, selected=(), depth=0):
        area = sum(shape.area for _, shape in selected)
        if area > self.best_area:
            self.best_area, self.best = area, selected
        if region.interiors:
            return None
        grade, errors = eligibility('last', region, self.classify)
        if grade and not errors:
            final = {**used, grade: used[grade] + region.area}
            if not area_constraints(final, 0, DOMAIN.area)['failures']:
                return (*selected, (grade, region))
        if depth >= 6 or self.exhausted():
            return None
        next_states = []
        inner = region.buffer(LENGTH_EPS)
        checked = 0
        for length, a, b in boundary_choices(region):
            for sag in (0., min(22., .05 * length), -min(22., .05 * length)):
                if self.exhausted() or checked >= (760 if depth == 0 else 110):
                    break
                self.splits += 1
                checked += 1
                line = cut_line(a, b, sag)
                body = LineString(list(line.coords)[1:-1])
                if not inner.covers(body):
                    continue
                parts = components(split(region, line))
                if len(parts) != 2 or abs(region.area - sum(p.area for p in parts)) > AREA_EPS:
                    continue
                if min(part.area for part in parts) < 40_000:
                    continue
                for cell, rest in [parts, parts[::-1]]:
                    grade, reasons = eligibility('ear', cell, self.classify)
                    if reasons or grade is None or cell.interiors:
                        continue
                    area_after = {**used, grade: used[grade] + cell.area}
                    if area_constraints(area_after, rest.area, DOMAIN.area)['failures']:
                        continue
                    self.passing_ear_count += 1
                    unmet_before = max(0., BANDS[grade][0] * DOMAIN.area - used[grade])
                    score = (.5 * (rest.area / rest.convex_hull.area)
                             + .5 * (cell.area / cell.convex_hull.area)
                             + min(unmet_before, cell.area) / region.area)
                    next_states.append((score, cell, rest, grade, area_after))
            if self.exhausted() or checked >= (760 if depth == 0 else 110):
                break
        seen = set()
        for _, cell, rest, grade, allocations in sorted(next_states, key=lambda row: -row[0]):
            cell_key = round(cell.centroid.x / 30), round(cell.centroid.y / 30), round(cell.area / 15000)
            if cell_key in seen:
                continue
            seen.add(cell_key)
            outcome = self.plan(rest, allocations, (*selected, (grade, cell)), depth + 1)
            if outcome:
                return outcome
            if len(seen) >= 7 or self.exhausted():
                break
        return None


def main():
    sys.path.insert(0, sys.argv[1])
    from natural_stone_studio.core.grading import GradeClassifier

    previous = json.loads((HERE / 'A-fixed-fill.json').read_bytes())
    held = {key: decode(wkb) for key, wkb in previous['geometry'].items() if key not in RELEASED}
    free, = components(DOMAIN.difference(unary_union(list(held.values()))))
    digest, _ = focus_profile('A')
    grader = GradeClassifier()
    used = {grade: sum(shape.area for key, shape in held.items() if key.startswith(grade)) for grade in BANDS}
    planner = NeckPlanner(grader.classify)
    pieces = planner.plan(free, used)
    output = dict(held)
    for i, (grade, shape) in enumerate(pieces or planner.best, 1):
        output[f'{grade}-LOCAL-{i:02}'] = shape
    remaining = DOMAIN.difference(unary_union(list(output.values())))
    assert all(output[key].wkb_hex == previous['geometry'][key] for key in held)
    result = {'released': RELEASED, 'remnant_after_release_mm2': free.area,
              'cuts_checked': planner.splits, 'passing_ear_count': planner.passing_ear_count,
              'elapsed_s': monotonic() - planner.started, 'finished': pieces is not None,
              'remaining_mm2': remaining.area, 'reference_sha256': digest,
              'layout': {key: shape.wkb_hex for key, shape in output.items()}, 'remaining': remaining.wkb_hex}
    if pieces:
        result['audit'] = audit_layout(output)
    (HERE / 'A-local-neck.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(result['finished'], planner.splits, planner.passing_ear_count, result['remaining_mm2'])


if __name__ == '__main__':
    main()
