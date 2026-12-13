"""Replay A failures and test a locally extended B seam without moving small boards."""

from dataclasses import asdict
import json
from math import hypot
from pathlib import Path
import sys

from shapely import from_wkb
from shapely.geometry import LineString, Polygon
from shapely.ops import linemerge, substring, unary_union

from allocate import RETILE, area_deviation, area_shares, classify_pair, cut_pieces, match_full


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, result):
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2,
                               default=lambda shape: shape.wkb_hex) + '\n', encoding='utf-8', newline='\n')


def grade_info(classifier, label, piece):
    row = {'type': piece.geom_type, 'area_mm2': piece.area, 'valid_polygon': False}
    if piece.geom_type == 'Polygon' and piece.is_valid and not piece.interiors and not piece.is_empty:
        result = classifier.classify(label, piece)
        row.update(valid_polygon=True, grade=result.grade.value if result.grade else None,
                   reasons=result.reasons, measure=asdict(result.measure))
    return row


def diagnose_a(out, classifier):
    geometry = load(RETILE / 'A-extra-small-geometry.json')
    stones = {key: from_wkb(bytes.fromhex(wkb)) for key, wkb in geometry['stones'].items()}
    original = load(out / 'A-edge.json')
    data = []
    for step in original['steps']:
        for attempt in step['attempts']:
            if 'footprint_mm' not in attempt:
                continue
            donor = stones[attempt['donor']]
            small = donor.intersection(Polygon(attempt['footprint_mm']))
            rest = donor.difference(small)
            data.append({'donor': attempt['donor'], 'position_fraction': attempt['position_fraction'],
                         'small': grade_info(classifier, 'S', small),
                         'remaining': grade_info(classifier, attempt['donor'], rest)})
    write(out / 'A-edge-failure-detail.json', data)
    print('A footprint failures remeasured:', len(data))


def extend_end(current, towards, length=3.0):
    dx, dy = current[0]-towards[0], current[1]-towards[1]
    norm = hypot(dx, dy)
    return (current[0]+dx/norm*length, current[1]+dy/norm*length) if norm else current


def continue_b(out, classifier):
    from natural_stone_studio.core.engine import EngineInput, PavingEngine
    from natural_stone_studio.core.topology import build_shared_seam_topology, validate_closed_regions
    from natural_stone_studio.reference_paving import write_preview
    from replay import check_full

    layout = load(out / 'B-edge-geometry.json')
    boundary = from_wkb(bytes.fromhex(layout['boundary_wkb']))
    stones = {key: from_wkb(bytes.fromhex(wkb)) for key, wkb in layout['stones'].items()}
    original_curves = layout['topology']['seams']
    protected = {}
    for key, polygon in stones.items():
        grade = classifier.classify(key, polygon)
        if grade.valid and grade.grade.value == 'S':
            protected[key] = polygon.wkb_hex
    args = ((PavingEngine, EngineInput), build_shared_seam_topology, validate_closed_regions)
    _, baseline = check_full(boundary, stones, *args)
    old_shares = area_shares(stones, classifier, boundary.area)
    attempts, viable = [], []
    g009_seam = stones['G004'].boundary.intersection(stones['G009'].boundary)
    for donor in ('G002', 'G005'):
        pair = {'G004', donor}
        source_lines = [from_wkb(bytes.fromhex(seam['geometry'])) for seam in original_curves.values()
                        if {use['stone_id'] for use in seam['uses']} == pair]
        union = stones['G004'].union(stones[donor])
        if len(source_lines) == 0 or union.geom_type != 'Polygon' or union.interiors:
            attempts.append({'donor': donor, 'status': 'cannot_find_single_existing_seam_or_pair'})
            continue
        merged = unary_union(source_lines)
        chain = merged if merged.geom_type == 'LineString' else linemerge(merged)
        if chain.geom_type != 'LineString':
            attempts.append({'donor': donor, 'status': 'original_seam_is_not_one_curve'})
            continue
        start, end = chain.interpolate(0), chain.interpolate(1, normalized=True)
        if end.distance(g009_seam) < start.distance(g009_seam):
            chain = LineString(list(chain.coords)[::-1])
        keep = list(substring(chain, 0.4, 1, normalized=True).coords)
        for fraction in (.30, .50, .70):
            point = g009_seam.interpolate(fraction, normalized=True).coords[0]
            path = [extend_end(point, keep[0]), point, *keep, extend_end(keep[-1], keep[-2])]
            row = {'donor': donor, 'fraction': fraction, 'cut_mm': path}
            attempts.append(row)
            pieces = cut_pieces(union, LineString(path))
            if not pieces:
                row['status'] = 'not_two_connected_pieces'
                continue
            grades = classify_pair(classifier, pieces)
            row['local'] = [grade_info(classifier, 'piece', part) for part in pieces]
            if not grades or 'S' in grades:
                row['status'] = 'not_two_qualified_non_small'
                continue
            pieces.sort(key=lambda p: -p.intersection(stones['G004']).area)
            candidate = {**stones, 'G004': pieces[0], donor: pieces[1]}
            shares = area_shares(candidate, classifier, boundary.area)
            if area_deviation(shares) > area_deviation(old_shares) + 1e-10:
                row['status'] = 'grade_area_worsened'
                continue
            viable.append((row, candidate))
    chosen = None
    for row, candidate in viable[:4]:
        passed, topology, quality = match_full(boundary, candidate, protected, baseline, args)
        row['full_review'] = quality
        if passed and 'G009' not in quality['small_cluster_violations']:
            row['status'] = 'selected'
            chosen = {'attempt': row, 'shares': area_shares(candidate, classifier, boundary.area),
                      'quality': quality, 'unchanged_small_ids': sorted(protected)}
            write(out / 'B-extension-geometry.json', {'boundary_wkb': boundary.wkb_hex,
                                                     'stones': {key: p.wkb_hex for key,p in candidate.items()},
                                                     'topology': asdict(topology)})
            write_preview(boundary, topology, out / 'B-extension-diagnostic.svg')
            break
        row['status'] = 'full_check_refused'
    write(out / 'B-extension.json', {'baseline': baseline, 'attempts': attempts, 'chosen': chosen})
    print('B extension:', len(attempts), 'accepted:', bool(chosen))


if __name__ == '__main__':
    sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
    from natural_stone_studio.core.grading import GradeClassifier

    out = Path(__file__).resolve().parent
    if sys.argv[2] == 'A':
        diagnose_a(out, GradeClassifier())
    else:
        continue_b(out, GradeClassifier())
