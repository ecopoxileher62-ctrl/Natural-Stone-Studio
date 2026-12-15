"""Fill the saved A remainder with deterministic area-led shared cuts."""

from functools import lru_cache
from hashlib import sha256
from itertools import product
import json
from math import atan2, cos, hypot, pi, sin
import sys
from time import monotonic

from shapely.geometry import Polygon
from shapely.ops import unary_union

from construct_seam import AREA_EPS, DOMAIN, HERE, components, decode, focus_profile
from admission import BANDS, area_constraints, eligibility


GRADES = ('P', 'M', 'S')
LEAF_COUNTS = (1, 6, 5)
AREA_SHARES = (.36, .53, .11)
MAX_SPLITS = 6000
MAX_SECONDS = 39


class BudgetReached(RuntimeError):
    pass


class BranchReached(RuntimeError):
    pass


class Planner:
    def __init__(self, classify, targets, reference_aspect, max_splits=MAX_SPLITS, max_seconds=MAX_SECONDS):
        self.classify = classify
        self.targets = targets
        self.reference_aspect = reference_aspect
        self.started = monotonic()
        self.max_splits = max_splits
        self.max_seconds = max_seconds
        self.splits = 0
        self.best = ()
        self.branch_end = max_splits
        self.spread = False

    def check_budget(self):
        if self.splits >= self.max_splits or monotonic() - self.started > self.max_seconds:
            raise BudgetReached
        if self.splits >= self.branch_end:
            raise BranchReached

    def spread_search(self, shape, counts):
        self.spread = True
        choices = self.options(shape, counts)
        first_cuts = set()
        for _, a, b, left, right in choices:
            identity = tuple(round(value) for value in (*left.centroid.coords[0], left.area / 10000))
            if identity in first_cuts:
                continue
            first_cuts.add(identity)
            self.branch_end = min(self.splits + 650, self.max_splits)
            try:
                done = self.search(left, a)
                if done is not None:
                    rest = self.search(right, b, done)
                    if rest is not None:
                        return done + rest
            except BranchReached:
                continue
        return None

    def mass(self, counts):
        return sum(count * target for count, target in zip(counts, self.targets))

    @lru_cache(maxsize=256)
    def assignments(self, counts):
        options = []
        for a in product(*(range(n + 1) for n in counts)):
            if a == (0, 0, 0) or a == counts:
                continue
            b = tuple(n - c for n, c in zip(counts, a))
            fraction = self.mass(a) / self.mass(counts)
            if a[2] and a[2] == sum(a) > 1 or b[2] and b[2] == sum(b) > 1:
                continue
            options.append((fraction, a, b))
        balanced = sorted(options, key=lambda row: (abs(.5 - row[0]),
                          abs(row[1][2] * sum(row[2]) - row[2][2] * sum(row[1])), row[1]))
        special = [row for row in options if min(sum(row[1]), sum(row[2])) == 1]
        diverse = list(dict.fromkeys(balanced[:10] + special))
        return diverse

    def leaf(self, shape, counts):
        if shape.geom_type != 'Polygon' or shape.interiors or not shape.is_valid:
            return None
        required = GRADES[counts.index(1)]
        grade, failures = eligibility(required, shape, self.classify)
        return ((required, shape),) if grade == required and not failures else None

    def search(self, shape, counts, committed=()):
        if len(committed) > len(self.best):
            self.best = committed
        if sum(counts) == 1:
            return self.leaf(shape, counts)
        self.check_budget()
        for score, a, b, left, right in self.options(shape, counts):
            if sum(a) > sum(b):
                a, b, left, right = b, a, right, left
            done = self.search(left, a, committed)
            if done is None:
                continue
            done_right = self.search(right, b, committed + done)
            if done_right is not None:
                return done + done_right
        return None

    def options(self, shape, counts):
        centre = shape.centroid
        ring = list(shape.minimum_rotated_rectangle.exterior.coords)[:4]
        edge = max(zip(ring, ring[1:] + ring[:1]), key=lambda pair: hypot(
            pair[0][0] - pair[1][0], pair[0][1] - pair[1][1]))
        axis = atan2(edge[1][1] - edge[0][1], edge[1][0] - edge[0][0]) % pi
        angles = (axis, axis + pi / 2, axis + pi / 6, axis - pi / 6, axis + pi / 3, axis - pi / 3)
        options = []
        cuts = {}
        for fraction, a, b in self.assignments(counts):
            for index, angle in enumerate(angles):
                self.check_budget()
                key = round(fraction, 12), index
                if key not in cuts:
                    self.splits += 1
                    cuts[key] = cut_at_fraction(shape, centre, angle, fraction)
                cut = cuts[key]
                if cut is None:
                    continue
                left, right = cut
                if (sum(a) == 1 and self.leaf(left, a) is None
                        or sum(b) == 1 and self.leaf(right, b) is None):
                    continue
                score = .04 * abs(.5 - fraction) + sum(
                    1 - part.area / part.convex_hull.area + .02 * bool(part.interiors)
                    + .015 * abs(box_aspect(part) - self.reference_aspect)
                    for part in cut)
                if self.spread:
                    for part in cut:
                        core = part.buffer(-100, quad_segs=3)
                        # Penalize long thin tails and separated working space.
                        score += .11 * (1 - core.buffer(100, quad_segs=3).area / part.area)
                        score += .04 * max(0, len(components(core)) - 1)
                options.append((score, a, b, left, right))
        return sorted(options, key=lambda row: row[0])


def box_aspect(shape):
    xy = list(shape.minimum_rotated_rectangle.exterior.coords)[:3]
    sides = sorted(hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(xy, xy[1:]))
    return sides[1] / sides[0]


def cut_at_fraction(shape, centre, angle, fraction):
    """One low-frequency common curve, positioned by area bisection."""
    c, s = cos(angle), sin(angle)
    cx, cy = centre.x, centre.y
    lo_x, lo_y, hi_x, hi_y = shape.bounds
    extent = hypot(hi_x - lo_x, hi_y - lo_y)
    probe = [(c * (x - cx) + s * (y - cy), -s * (x - cx) + c * (y - cy))
             for x, y in shape.exterior.coords]
    lo = min(x for x, _ in probe) - extent * .1
    hi = max(x for x, _ in probe) + extent * .1
    low_y, high_y = min(y for _, y in probe) - 1, max(y for _, y in probe) + 1
    span = high_y - low_y

    def xy(u, v):
        return cx + c * u - s * v, cy + s * u + c * v

    offset = [(.048 * sin(pi * t) + .025 * sin(2 * pi * t), low_y + span * t)
              for t in (i / 12 for i in range(13))]
    desired = shape.area * fraction
    for _ in range(15):
        at = (lo + hi) / 2
        chain = [xy(at + u * span, v) for u, v in offset]
        mask = Polygon([xy(-2 * extent, low_y), *chain, xy(-2 * extent, high_y)])
        left = shape.intersection(mask)
        if left.area < desired:
            lo = at
        else:
            hi = at
    right = shape.difference(mask)
    if (left.geom_type != 'Polygon' or right.geom_type != 'Polygon'
            or not left.is_valid or not right.is_valid or min(left.area, right.area) <= AREA_EPS):
        return None
    return left, right


def audit_layout(stones):
    from natural_stone_studio.core.engine import EngineInput, GlobalQualityCoordinator
    from natural_stone_studio.core.grading import GradeClassifier
    from natural_stone_studio.core.topology import build_shared_seam_topology
    from natural_stone_studio.io_dxf import audit_paving_dxf, export_paving_dxf

    topology = build_shared_seam_topology(DOMAIN, stones)
    adjacency = sorted({tuple(sorted(use.stone_id for use in seam.uses))
                        for seam in topology.seams.values() if not seam.is_boundary and len(seam.uses) == 2})
    request = EngineInput(boundary=DOMAIN, stones=stones, adjacency=tuple(adjacency), topology=topology)
    quality = GlobalQualityCoordinator().evaluate(request)
    grader = GradeClassifier()
    measures = {key: grader.classify(key, geom) for key, geom in stones.items()}
    areas = {grade: sum(r.measure.area_mm2 for r in measures.values()
                        if r.valid and r.grade.value == grade
                        and 5 <= r.measure.effective_edge_count <= 8) / DOMAIN.area for grade in GRADES}
    export = HERE / 'A-fixed-fill.dxf'
    try:
        export_paving_dxf(DOMAIN, stones, export, topology=topology)
        cad = {'sha256': sha256(export.read_bytes()).hexdigest(), 'readback': audit_paving_dxf(export)}
    except ValueError as error:
        cad = {'error': str(error)}
    return {'engine_passed': quality.passed, 'hard_errors': [issue.code for issue in quality.hard_errors],
            'warnings': [issue.code for issue in quality.issues if issue not in quality.hard_errors],
            'area_ratios': areas, 'grade_ratios_pass': all(lo <= areas[g] <= hi for g, (lo, hi) in BANDS.items()),
            'small_cluster': quality.grade_report.small_cluster_violations,
            'stone_edges': {key: r.measure.effective_edge_count for key, r in measures.items()},
            'adjacency': adjacency, 'dxf_audit': cad}


def main():
    sys.path.insert(0, sys.argv[1])
    from natural_stone_studio.core.grading import GradeClassifier

    digest, aspect = focus_profile('A')
    classify = GradeClassifier().classify
    resume = '--resume' in sys.argv[2:]
    spread = '--spread' in sys.argv[2:]
    if resume:
        initial = json.loads((HERE / 'A-fixed-fill.json').read_bytes())
        hold = {key: decode(wkb) for key, wkb in initial['geometry'].items()}
        free, = components(decode(initial['remaining']))
        counts = (0, 2, 2)
        small = max(initial['remaining_budget']['required_mm2']['S'], 0.10 * DOMAIN.area / 6 * counts[2])
        targets = (0, (free.area - small) / counts[1], small / counts[2])
        planner = Planner(classify, targets, aspect, max_splits=2000, max_seconds=25)
    else:
        initial = json.loads((HERE / 'place-pins.json').read_bytes())['A']
        hold = {f'{k}1': decode(wkb) for k, wkb in initial['frozen_wkb'].items()}
        hold['P1'] = decode(initial['geometry'])
        free, = (decode(wkb) for wkb in initial['remaining'])
        counts = LEAF_COUNTS
        targets = tuple((share * DOMAIN.area - hold[f'{grade}1'].area) / count
                        for grade, share, count in zip(GRADES, AREA_SHARES, counts))
        planner = Planner(classify, targets, aspect)
    assert abs(DOMAIN.area - free.area - sum(geom.area for geom in hold.values())) < AREA_EPS
    try:
        pieces = planner.spread_search(free, counts) if spread else planner.search(free, counts)
        stop = 'partition_found' if pieces else 'candidate_tree_exhausted'
    except BudgetReached:
        pieces, stop = None, 'bound_reached'
    recorded = pieces if pieces else planner.best
    stones = dict(hold)
    areas = {grade: sum(shape.area for key, shape in hold.items() if key.startswith(grade)) for grade in GRADES}
    for i, (grade, geom) in enumerate(recorded, len(hold) + 1 if resume else 2):
        stones[f'{grade}{i}'] = geom
        areas[grade] += geom.area
    remaining = DOMAIN.difference(unary_union(list(stones.values())))
    result = {'reference_sha256': digest, 'domain_mm2': DOMAIN.area, 'stop': stop, 'split_trials': planner.splits,
              'elapsed_s': monotonic() - planner.started, 'connected_frozen_count': len(stones),
              'coverage_mm2': DOMAIN.area - remaining.area, 'remaining_mm2': remaining.area,
              'remaining_budget': area_constraints(areas, remaining.area, DOMAIN.area),
              'geometry': {key: shape.wkb_hex for key, shape in stones.items()}, 'remaining': remaining.wkb_hex}
    if pieces:
        result['audit'] = audit_layout(stones)
    name = 'A-fixed-resume.json' if resume else 'A-fixed-spread.json' if spread else 'A-fixed-fill.json'
    (HERE / name).write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(stop, planner.splits, len(stones), round(remaining.area, 2))


if __name__ == '__main__':
    main()
