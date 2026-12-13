"""Bounded generation-stage reservation trial using the archived regional layouts."""

from collections import Counter
from hashlib import sha256
import json
from math import cos, hypot, pi, sin
from pathlib import Path
import sys

from shapely import from_wkb
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import split, unary_union

RETILE = Path(__file__).resolve().parents[1] / 'retile'
sys.path.insert(0, str(RETILE))
from replay import AREA_TOLERANCE, TARGETS, area_deviation, area_shares, check_full


def cut_pieces(donor, blade):
    pieces = list(split(donor, blade).geoms)
    if len(pieces) != 2 or any(not p.is_valid or p.is_empty or p.interiors for p in pieces):
        return None
    if unary_union(pieces).symmetric_difference(donor).area > AREA_TOLERANCE:
        return None
    return pieces


def classify_pair(classifier, pieces):
    grades = [classifier.classify(str(index), piece) for index, piece in enumerate(pieces)]
    if not all(grade.valid and 200.0 - 1e-6 <= grade.measure.minor_bbox_width_mm <= 1200.0 + 1e-6
               for grade in grades):
        return None
    return [grade.grade.value for grade in grades]


def match_full(boundary, candidate, protected, before, full_args):
    if not all(candidate[key].wkb_hex == value for key, value in protected.items()):
        raise AssertionError('A fixed qualified small board was changed')
    topology, after = check_full(boundary, candidate, *full_args)
    passed = (after['engine_accepted'] and not after['four_way_nodes_mm'] and not after['closed_errors']
              and set(after['small_cluster_violations']) <= set(before['small_cluster_violations'])
              and after['overlap_mm2'] <= AREA_TOLERANCE and after['missing_mm2'] <= AREA_TOLERANCE)
    return passed, topology, after


def separate_cluster(boundary, stones, protected, before, classifier, full_args, *, joint=False):
    original = stones['G004']
    shared = original.boundary.intersection(stones['G009'].boundary)
    initial_share = area_shares(stones, classifier, boundary.area)
    attempts = []
    eligible = []
    for neighbor in (('G002', 'G005') if joint else ('RIM-M',)):
        donor = original.union(stones[neighbor]) if joint else original
        if donor.geom_type != 'Polygon' or not donor.is_valid or donor.interiors:
            continue
        center = donor.representative_point()
        extent = hypot(*[b - a for a, b in zip(donor.bounds[:2], donor.bounds[2:])]) * 2
        for t in (.30, .50, .70):
            x, y = shared.interpolate(t, normalized=True).coords[0]
            length = hypot(center.x-x, center.y-y)
            if length <= 1e-9:
                continue
            ux, uy = (center.x-x)/length, (center.y-y)/length
            for angle in (-pi / 6, 0, pi / 6):
                vx, vy = ux*cos(angle)-uy*sin(angle), uy*cos(angle)+ux*sin(angle)
                blade = LineString([(x-extent*vx, y-extent*vy), (x+extent*vx, y+extent*vy)])
                record = {'neighbor': neighbor, 'junction_fraction': t, 'angle_deg': angle * 180/pi,
                          'junction_mm': [x, y]}
                attempts.append(record)
                pieces = cut_pieces(donor, blade)
                grades = classify_pair(classifier, pieces) if pieces else None
                if not grades or 'S' in grades:
                    record['status'] = 'not_two_non_small_qualified_boards'
                    continue
                pieces.sort(key=lambda p: -p.area)
                candidate = {**stones, 'G004': pieces[0], neighbor: pieces[1]}
                shares = area_shares(candidate, classifier, boundary.area)
                if area_deviation(shares) > area_deviation(initial_share) + 1e-10:
                    record['status'] = 'worse_area_grade'
                    continue
                record['status'] = 'eligible'
                eligible.append((record, candidate))
    for record, candidate in eligible[:4]:
        passed, topology, after = match_full(boundary, candidate, protected, before, full_args)
        record['quality'] = after
        if passed and 'G009' not in after['small_cluster_violations']:
            record['status'] = 'selected'
            return candidate, topology, after, attempts
        record['status'] = 'full_check_refused'
    return stones, None, before, attempts


def corner_cut(donor, vertex, requested_area):
    x, y = vertex
    center = donor.representative_point()
    length = hypot(center.x-x, center.y-y)
    if length <= 1e-8:
        return None
    ux, uy = (center.x-x)/length, (center.y-y)/length
    extent = hypot(*[b-a for a,b in zip(donor.bounds[:2], donor.bounds[2:])]) * 2

    def point(u, v):
        return x + u*ux - v*uy, y + u*uy + v*ux

    def seam(depth):
        return [point(depth, -extent), point(depth + 70.0, -90.0),
                point(depth + 70.0, 90.0), point(depth, extent)]

    low, high = -90.0, extent
    for _ in range(14):
        middle = (low + high) / 2
        cap = Polygon([point(-extent, -extent), *seam(middle), point(-extent, extent)])
        if donor.intersection(cap).area < requested_area:
            low = middle
        else:
            high = middle
    return LineString(seam((low+high)/2))


def edge_footprints(polygon, budget, width):
    from natural_stone_studio.core.semantic_geometry import _clean_ring, _collapse_collinear

    points = _collapse_collinear(_clean_ring(orient(polygon, sign=1).exterior.coords))
    edges = [(hypot(b[0]-a[0], b[1]-a[1]), a, b) for a,b in zip(points, points[1:]+points[:1])]
    outline = [(0,-4), (width,-4), (width+22,.44), (width-40,1.0), (45,1.04), (-24,.58)]
    unit_area = Polygon([(x, max(0, y)) for x,y in outline]).area
    height = budget / unit_area
    for length, a, b in sorted((edge for edge in edges if edge[0] >= width + 30.0), reverse=True)[:3]:
        ux, uy = (b[0]-a[0])/length, (b[1]-a[1])/length
        for fraction in (1/3, 2/3):
            start = 28.0 + (length-width-35.0)*fraction
            points_world = [(a[0]+(start+x)*ux-depth*y*uy,
                             a[1]+(start+x)*uy+depth*y*ux)
                            for x,y,depth in ((x, y, 1.0 if y < 0 else height) for x,y in outline)]
            yield a, b, fraction, Polygon(points_world)


def reserve_options(polygon, budget, corners, *, edge_width):
    if edge_width is not None:
        for start, end, fraction, footprint in edge_footprints(polygon, budget, edge_width):
            small = polygon.intersection(footprint)
            rest = polygon.difference(small)
            pieces = [small, rest] if all(p.geom_type == 'Polygon' and p.is_valid and not p.is_empty
                                         and not p.interiors for p in (small, rest)) else None
            record = {'edge_mm': [start, end], 'position_fraction': fraction,
                      'footprint_mm': list(footprint.exterior.coords)}
            yield record, pieces
        return
    corners_in_range = [(point, turn) for point, turn, _, _ in corners(polygon) if 22.0 <= turn <= 125.0]
    for vertex, turn in sorted(corners_in_range, key=lambda row: (abs(row[1]-75), row[0]))[:6]:
        blade = corner_cut(polygon, vertex, budget)
        record = {'corner_mm': vertex, 'corner_turn_deg': turn}
        if blade is not None:
            record['cut_coordinates_mm'] = list(blade.coords)
        yield record, cut_pieces(polygon, blade) if blade is not None else None


def reserve_once(boundary, stones, protected, before, classifier, full_args, budget, corners, step, *, edge_width=None):
    area = boundary.area
    shares = area_shares(stones, classifier, area)
    donors = []
    for key, polygon in stones.items():
        if key in protected:
            continue
        grade = classifier.classify(key, polygon)
        if grade.valid and grade.grade.value in ('P', 'M'):
            letter = grade.grade.value
            available = (shares[letter] - TARGETS[letter][0]) * area
            if available >= budget * 0.98:
                surplus = shares[letter] - TARGETS[letter][1]
                donors.append((-surplus, -polygon.area, key))
    attempts, eligible = [], []
    for _, _, key in sorted(donors)[:4]:
        polygon = stones[key]
        for index, (record, pieces) in enumerate(reserve_options(polygon, budget, corners, edge_width=edge_width)):
            record['donor'] = key
            attempts.append(record)
            grades = classify_pair(classifier, pieces) if pieces else None
            if not grades or grades.count('S') != 1:
                record['status'] = 'not_one_small_and_one_qualified_non_small'
                continue
            index = grades.index('S')
            sid = f'RESERVE-S{step}'
            candidate = {**stones, key: pieces[1-index], sid: pieces[index]}
            new_shares = area_shares(candidate, classifier, area)
            score = area_deviation(new_shares)
            if score >= area_deviation(shares) - 1e-10:
                record['status'] = 'no_area_improvement'
                continue
            record.update(status='eligible', area_shares=new_shares, new_small_id=sid)
            eligible.append((score, key, index, record, candidate))
    for _, _, _, record, candidate in sorted(eligible, key=lambda item: item[:3])[:4]:
        passed, topology, after = match_full(boundary, candidate, protected, before, full_args)
        record['quality'] = after
        if passed and (edge_width is not None or not after['small_cluster_violations']):
            record['status'] = 'selected'
            protected[record['new_small_id']] = candidate[record['new_small_id']].wkb_hex
            return candidate, topology, after, attempts
        record['status'] = 'full_check_refused'
    return stones, None, before, attempts


def run(style, output, phase):
    from dataclasses import asdict
    from natural_stone_studio.core.engine import EngineInput, PavingEngine
    from natural_stone_studio.core.grading import GradeClassifier
    from natural_stone_studio.core.semantic_geometry import semantic_corners
    from natural_stone_studio.core.topology import build_shared_seam_topology, validate_closed_regions
    from natural_stone_studio.reference_paving import write_preview

    source = {'A': 'A-extra-small-geometry.json', 'B': 'B-next-noded-geometry.json'}[style]
    if style == 'B' and phase in ('reserve','edge'):
        for alternative in ('B-separate-union-geometry.json', 'B-separate-geometry.json'):
            if (output / alternative).exists():
                source = alternative
                break
    path = RETILE / source if (RETILE / source).exists() else output / source
    raw = path.read_bytes()
    layout = json.loads(raw)
    boundary = from_wkb(bytes.fromhex(layout['boundary_wkb']))
    stones = {key: from_wkb(bytes.fromhex(wkb)) for key, wkb in layout['stones'].items()}
    classifier = GradeClassifier()
    full_args = ((PavingEngine, EngineInput), build_shared_seam_topology, validate_closed_regions)
    protected = {}
    for key, polygon in stones.items():
        grade = classifier.classify(key, polygon)
        if grade.valid and grade.grade.value == 'S':
            protected[key] = polygon.wkb_hex
    if style == 'B':
        assert {'G006', 'G008', 'G009', 'G012', 'RESTORED-S'} <= protected.keys()
    baseline_protected = dict(protected)
    baseline_shares = area_shares(stones, classifier, boundary.area)
    _, baseline = check_full(boundary, stones, *full_args)
    steps = []
    topology = None
    quality = baseline
    if phase in ('separate', 'separate-union'):
        stones, topology, quality, tries = separate_cluster(boundary, stones, protected, baseline, classifier,
                                                            full_args,joint=phase == 'separate-union')
        steps.append({'attempts': tries})
    else:
        for step in range(1,4):
            shares = area_shares(stones, classifier, boundary.area)
            if area_deviation(shares) <= 1e-10 or (quality['small_cluster_violations'] and phase != 'edge'):
                break
            needed = boundary.area * max(TARGETS['S'][0] - shares.get('S', 0.0),
                                         shares.get('P', 0.0) - TARGETS['P'][1],
                                         shares.get('M', 0.0) - TARGETS['M'][1])
            budget = min(180_000.0, max(112_000.0, needed / (4-step)))
            candidate, next_topology, next_quality, tries = reserve_once(
                boundary, stones, protected, quality, classifier, full_args, budget, semantic_corners, step,
                edge_width={'edge': 335.0, 'edge-wide': 375.0}.get(phase),
            )
            steps.append({'budget_mm2': budget, 'attempts': tries})
            if next_topology is None:
                break
            stones, topology, quality = candidate, next_topology, next_quality
    assert all(stones[key].wkb_hex == wkb for key, wkb in baseline_protected.items())
    label = f'{style}-{phase}'
    if topology is not None:
        geometry = {'boundary_wkb': boundary.wkb_hex, 'stones': {key: p.wkb_hex for key,p in stones.items()},
                    'topology': asdict(topology)}
        (output / f'{label}-geometry.json').write_text(json.dumps(geometry, default=lambda shape: shape.wkb_hex) + '\n',
                                                      encoding='utf-8', newline='\n')
        write_preview(boundary, topology, output / f'{label}-diagnostic.svg')
    shares = area_shares(stones, classifier, boundary.area)
    result = {'source': source, 'source_sha256': sha256(raw.replace(b'\r\n', b'\n')).hexdigest(),
              'phase': phase, 'pinned_s_ids': sorted(baseline_protected), 'baseline_shares': baseline_shares,
              'before': baseline, 'after': quality, 'shares': shares, 'area_mix_passed': area_deviation(shares) <= 1e-10,
              'steps': [{'counts': dict(Counter(attempt['status'] for attempt in step['attempts'])), **step}
                        for step in steps]}
    (output / f'{label}.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n',
                                        encoding='utf-8', newline='\n')
    print(label, shares, quality['small_cluster_violations'], [step['counts'] for step in result['steps']])


if __name__ == '__main__':
    sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
    run(sys.argv[2], Path(__file__).resolve().parent, sys.argv[3])
