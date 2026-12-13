"""Bounded two-stone partition audit over the actual PR #38 failure geometry."""

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
import json
from math import hypot
from pathlib import Path
import sys

from shapely import from_wkb
from shapely.geometry import LineString, Point
from shapely.ops import split, unary_union


ROOT = Path(__file__).resolve().parents[1]
CASES = {
    'A': ('A-guard-union-replay.json', 'stones', 'G010'),
    'B-rim': ('B-guard/geometry.json', 'raw_stones', 'G010'),
    'B-grade': ('B-area/geometry.json', 'shaped_stones', 'G014'),
    'B-next': ('retile/B-grade-anchored-geometry.json', 'stones', 'G001'),
}
AREA_TOLERANCE = 1e-3
TARGETS = {'P': (0.30, 0.40), 'M': (0.45, 0.55), 'S': (0.10, 0.20)}


def axes(outline, shared):
    rect = list(outline.minimum_rotated_rectangle.exterior.coords)
    vectors = [(b[0] - a[0], b[1] - a[1]) for a, b in zip(rect[:2], rect[1:3])]
    lines = [geom for geom in getattr(shared, 'geoms', (shared,))
             if geom.geom_type == 'LineString' and not geom.is_empty]
    if lines:
        longest = max(lines, key=lambda line: line.length)
        a, b = longest.coords[0], longest.coords[-1]
        vectors.append((b[0] - a[0], b[1] - a[1]))
    result = []
    for x, y in vectors:
        norm = hypot(x, y)
        if norm == 0.0:
            continue
        ux, uy = x / norm, y / norm
        if any(abs(ux * vx + uy * vy) > 1.0 - 1e-8 for vx, vy in result):
            continue
        result.append((ux, uy))
    return result


def cutters(outline, shared, fractions=(0.35, 0.50, 0.65)):
    for index, (ux, uy) in enumerate(axes(outline, shared)):
        vx, vy = -uy, ux
        vertices = list(outline.exterior.coords)
        along = [x * ux + y * uy for x, y in vertices]
        across = [x * vx + y * vy for x, y in vertices]
        lo, hi = min(along), max(along)
        left, right = min(across), max(across)
        width = right - left

        def point(a, b):
            return a * ux + b * vx, a * uy + b * vy

        for fraction in fractions:
            center = left + fraction * width
            for bend in (0.0, -0.12, 0.12):
                line = LineString([
                    point(lo - width, center), point(lo + (hi - lo) * 0.5, center + bend * width),
                    point(hi + width, center),
                ])
                yield (index, fraction, bend), line


def area_shares(stones, classifier, total_area):
    groups = defaultdict(float)
    for key, polygon in stones.items():
        verdict = classifier.classify(key, polygon)
        grade = verdict.grade.value if verdict.valid else 'unqualified'
        groups[grade] += polygon.area / total_area
    return dict(groups)


def area_deviation(shares):
    return sum(max(0.0, low - shares.get(grade, 0.0), shares.get(grade, 0.0) - high)
               for grade, (low, high) in TARGETS.items())


def anchored_cutter(outline, cutter):
    clipped = outline.intersection(cutter)
    if clipped.geom_type != 'LineString' or clipped.is_empty:
        return None
    vertices = list(outline.exterior.coords)[:-1]
    points = list(clipped.coords)
    anchors = [min(vertices, key=lambda vertex: hypot(vertex[0] - x, vertex[1] - y))
               for x, y in (points[0], points[-1])]
    if anchors[0] == anchors[1] or any(hypot(a[0] - p[0], a[1] - p[1]) > 80.0
                                      for a, p in zip(anchors, (points[0], points[-1]))):
        return None
    return LineString([anchors[0], *points[1:-1], anchors[1]])


def local_trials(target, stones, protected, classifier, previous=None, *, anchor_direct=False):
    damaged = stones[target]
    adjacent = []
    for key, stone in stones.items():
        if key == target:
            continue
        common = damaged.boundary.intersection(stone.boundary)
        if common.length > 1e-6:
            adjacent.append((key, common))
    adjacent.sort(key=lambda row: (-row[1].length, row[0]))
    runs = []
    viable = []
    for donor, shared in [(key, common) for key, common in adjacent if key not in protected][:3]:
        neighbor = stones[donor]
        combined = damaged.union(neighbor)
        if combined.geom_type != 'Polygon' or not combined.is_valid or combined.interiors:
            runs.append({'donor': donor, 'status': 'invalid_pair_footprint'})
            continue
        inputs = cutters(combined, shared) if previous is None else (
            (tuple(row['axis_position_bend']), LineString(row['cut_coordinates_mm']))
            for row in previous if row['donor'] == donor
        )
        for parameters, cutter in inputs:
            attempt = {'donor': donor, 'axis_position_bend': parameters, 'cut_coordinates_mm': list(cutter.coords)}
            runs.append(attempt)
            if previous is not None or anchor_direct:
                cutter = anchored_cutter(combined, cutter)
                if cutter is None:
                    attempt['status'] = 'no_existing_vertex_within_80mm'
                    continue
                attempt['anchored_coordinates_mm'] = list(cutter.coords)
            pieces = list(split(combined, cutter).geoms)
            if len(pieces) != 2 or any(not poly.is_valid or poly.interiors for poly in pieces):
                attempt['status'] = 'not_two_valid_pieces'
                continue
            pieces.sort(key=lambda poly: -damaged.intersection(poly).area)
            grades = [classifier.classify(key, poly) for key, poly in zip((target, donor), pieces)]
            attempt['measurements'] = [asdict(grade.measure) for grade in grades]
            errors = sorted({reason for grade in grades for reason in grade.reasons})
            if any(grade.measure.minor_bbox_width_mm < 200.0 - 1e-6 for grade in grades):
                errors.append('BELOW_CANDIDATE_SHORT_SIDE_FLOOR')
            if any(grade.measure.minor_bbox_width_mm > 1200.0 + 1e-6 for grade in grades):
                errors.append('ABOVE_CANDIDATE_SHORT_SIDE_LIMIT')
            if errors:
                attempt.update(status='local_geometry_refused', reasons=errors)
                continue
            partition = unary_union(pieces)
            if (partition.symmetric_difference(combined).area > AREA_TOLERANCE or
                    sum(piece.area for piece in pieces) - partition.area > AREA_TOLERANCE):
                attempt['status'] = 'pair_area_not_conserved'
                continue
            attempt['status'] = 'eligible_for_full_review'
            trial = {**stones, target: pieces[0], donor: pieces[1]}
            viable.append((attempt, trial))
    return runs, viable, [{'stone_id': key, 'shared_mm': seam.length, 'protected_s': key in protected}
                          for key, seam in adjacent]


def check_full(boundary, stones, engine, topology_builder, closed_validator):
    engine_class, engine_input = engine
    topology = topology_builder(boundary, stones)
    adjacency = tuple(sorted({tuple(sorted(use.stone_id for use in seam.uses))
                              for seam in topology.seams.values() if not seam.is_boundary and len(seam.uses) == 2}))
    result = engine_class().validate_and_commit(engine_input(boundary, stones, adjacency=adjacency, topology=topology))
    owners = defaultdict(set)
    for seam in topology.seams.values():
        for x, y in (seam.geometry.coords[0], seam.geometry.coords[-1]):
            if boundary.boundary.distance(Point(x, y)) > 1e-5:
                owners[(round(x, 5), round(y, 5))].update(use.stone_id for use in seam.uses)
    report = result.report
    return topology, {
        'engine_accepted': result.accepted,
        'hard_errors': [issue.code for issue in report.hard_errors],
        'warnings': [issue.code for issue in report.issues if issue.severity.value == 'WARNING'],
        'small_cluster_violations': list(report.grade_report.small_cluster_violations),
        'closed_errors': list(closed_validator(boundary, stones, topology)),
        'four_way_nodes_mm': [node for node, ids in owners.items() if len(ids) >= 4],
        'overlap_mm2': report.overlap_area_mm2, 'missing_mm2': report.missing_area_mm2,
    }


def audit(case, out, *, anchored=False, anchor_direct=False, noded=False):
    from natural_stone_studio.core.engine import EngineInput, PavingEngine
    from natural_stone_studio.core.grading import GradeClassifier
    from natural_stone_studio.core.topology import build_shared_seam_topology, validate_closed_regions
    from natural_stone_studio.core.topology_owner import build_owner_aware_topology
    from natural_stone_studio.reference_paving import write_preview

    path, key, target = CASES[case]
    if case == 'B-next' and (ROOT / 'retile/B-restored-geometry.json').exists():
        path = 'retile/B-restored-geometry.json'
    layout = json.loads((ROOT / path).read_text(encoding='utf-8'))
    boundary = from_wkb(bytes.fromhex(layout['boundary_wkb']))
    stones = {sid: from_wkb(bytes.fromhex(geom)) for sid, geom in layout[key].items()}
    classifier = GradeClassifier()
    protected = {}
    for sid, polygon in stones.items():
        grade = classifier.classify(sid, polygon)
        if grade.valid and grade.grade.value == 'S':
            protected[sid] = polygon.wkb_hex
    base_mix = area_shares(stones, classifier, boundary.area)
    full_args = ((PavingEngine, EngineInput), build_owner_aware_topology, validate_closed_regions)
    _, baseline = check_full(boundary, stones, *full_args)
    builder = build_shared_seam_topology if noded else build_owner_aware_topology
    trial_args = ((PavingEngine, EngineInput), builder, validate_closed_regions)
    previous = None
    if anchored:
        initial = json.loads((out / f'{case}.json').read_text(encoding='utf-8'))
        previous = [row for row in initial['attempts'] if 'full_review' in row]
    runs, viable, adjacent = local_trials(target, stones, protected, classifier, previous, anchor_direct=anchor_direct)
    label = f'{case}-noded' if noded else f'{case}-anchored' if anchored or anchor_direct else case
    ordered = []
    for attempt, trial in viable:
        mixed = area_shares(trial, classifier, boundary.area)
        attempt['area_shares'] = mixed
        ordered.append((area_deviation(mixed), attempt['donor'], attempt['axis_position_bend'], attempt, trial))
    ordered.sort(key=lambda row: row[:3])
    chosen = None
    for _, _, _, attempt, trial in ordered[:4]:
        topology, quality = check_full(boundary, trial, *trial_args)
        attempt['full_review'] = quality
        preserved = all(trial[sid].wkb_hex == raw for sid, raw in protected.items())
        old_codes, new_codes = (set(quality_report['hard_errors']) for quality_report in (baseline, quality))
        new_cluster = ('SMALL_STONE_ADJACENCY_CLUSTER_DETECTED' in quality['warnings'] and
                       'SMALL_STONE_ADJACENCY_CLUSTER_DETECTED' not in baseline['warnings'])
        if (not preserved or quality['closed_errors'] or quality['four_way_nodes_mm'] or
                new_cluster or not new_codes < old_codes or quality['missing_mm2'] > AREA_TOLERANCE or
                quality['overlap_mm2'] > AREA_TOLERANCE):
            attempt['status'] = 'full_review_refused'
            continue
        attempt['status'] = 'local_improvement'
        chosen = {'attempt': attempt, 's_stones_preserved_byte_for_byte': sorted(protected),
                  'full_grade_area_passed': area_deviation(attempt['area_shares']) <= 1e-10}
        geometry = {'boundary_wkb': boundary.wkb_hex, 'stones': {sid: p.wkb_hex for sid, p in trial.items()},
                    'topology': asdict(topology)}
        (out / f'{label}-geometry.json').write_text(json.dumps(geometry, default=lambda shape: shape.wkb_hex) + '\n',
                                                  encoding='utf-8', newline='\n')
        write_preview(boundary, topology, out / f'{label}-diagnostic.svg')
        break
    result = {
        'case': label, 'fixture': path, 'target': target, 'protected_s_ids': sorted(protected),
        'baseline': baseline, 'baseline_area_shares': base_mix, 'neighbors': adjacent,
        'attempt_counts': dict(Counter(attempt['status'] for attempt in runs)), 'chosen': chosen, 'attempts': runs,
    }
    (out / f'{label}.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n',
                                    encoding='utf-8', newline='\n')
    print(label, len(runs), result['attempt_counts'], 'local improvement:', bool(chosen))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source_root', type=Path)
    parser.add_argument('case', choices=CASES)
    parser.add_argument('output', type=Path)
    parser.add_argument('--anchored', action='store_true')
    parser.add_argument('--anchor-direct', action='store_true')
    parser.add_argument('--noded', action='store_true')
    args = parser.parse_args()
    sys.path.insert(0, str(args.source_root.resolve()))
    args.output.mkdir(parents=True, exist_ok=True)
    audit(args.case, args.output, anchored=args.anchored, anchor_direct=args.anchor_direct, noded=args.noded)
