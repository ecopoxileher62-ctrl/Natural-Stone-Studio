"""Test one grade-improving split without editing any existing qualified small board."""

from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path
import sys

from shapely import from_wkb
from shapely.geometry import LineString
from shapely.ops import split, unary_union

from replay import AREA_TOLERANCE, TARGETS, area_deviation, area_shares, check_full, cutters


def try_extra_small(layout, out, style):
    from natural_stone_studio.core.engine import EngineInput, PavingEngine
    from natural_stone_studio.core.grading import GradeClassifier
    from natural_stone_studio.core.topology import build_shared_seam_topology, validate_closed_regions
    from natural_stone_studio.reference_paving import write_preview

    classifier = GradeClassifier()
    boundary = from_wkb(bytes.fromhex(layout['boundary_wkb']))
    stones = {sid: from_wkb(bytes.fromhex(geom)) for sid, geom in layout['stones'].items()}
    grades = {sid: classifier.classify(sid, stone) for sid, stone in stones.items()}
    protected = {sid: stones[sid].wkb_hex for sid, verdict in grades.items()
                 if verdict.valid and verdict.grade.value == 'S'}
    base_shares = area_shares(stones, classifier, boundary.area)
    donors = [(sid, stone) for sid, stone in stones.items() if grades[sid].valid and
              grades[sid].grade.value in ('P', 'M') and
              base_shares[grades[sid].grade.value] > TARGETS[grades[sid].grade.value][1]]
    donors.sort(key=lambda pair: (-pair[1].area, pair[0]))
    full_args = ((PavingEngine, EngineInput), build_shared_seam_topology, validate_closed_regions)
    _, baseline = check_full(boundary, stones, *full_args)
    attempts = []
    eligible = []
    for sid, donor in donors[:3]:
        for trimmings, cutter in cutters(donor, LineString(), (0.18, 0.30, 0.42, 0.58, 0.70, 0.82)):
            attempt = {'donor': sid, 'axis_position_bend': trimmings}
            attempts.append(attempt)
            pieces = list(split(donor, cutter).geoms)
            if len(pieces) != 2 or any(not piece.is_valid or piece.interiors for piece in pieces):
                attempt['status'] = 'not_two_valid_pieces'
                continue
            pieces.sort(key=lambda piece: -piece.area)
            local = [classifier.classify(key, piece) for key, piece in zip((sid, 'EXTRA-S'), pieces)]
            if (not all(grade.valid and grade.measure.minor_bbox_width_mm >= 200 - 1e-6
                        and grade.measure.minor_bbox_width_mm <= 1200 + 1e-6 for grade in local)
                    or not any(grade.grade.value == 'S' for grade in local)):
                attempt.update(status='stone_or_small_grade_refused', reasons=[grade.reasons for grade in local])
                continue
            if unary_union(pieces).symmetric_difference(donor).area > AREA_TOLERANCE:
                attempt['status'] = 'partition_not_conserved'
                continue
            trial = {**stones, sid: pieces[0], 'EXTRA-S': pieces[1]}
            shares = area_shares(trial, classifier, boundary.area)
            if area_deviation(shares) >= area_deviation(base_shares) - 1e-10:
                attempt['status'] = 'grade_area_not_improved'
                continue
            attempt.update(status='eligible_for_full_review', area_shares=shares,
                           cut_coordinates_mm=list(cutter.coords), measurements=[asdict(grade.measure) for grade in local])
            eligible.append((area_deviation(shares), sid, trimmings, attempt, trial))
    chosen = None
    for _, _, _, attempt, trial in sorted(eligible, key=lambda row: row[:3])[:4]:
        topology, quality = check_full(boundary, trial, *full_args)
        attempt['full_review'] = quality
        kept = all(trial[sid].wkb_hex == value for sid, value in protected.items())
        if (not kept or not quality['engine_accepted'] or quality['closed_errors'] or quality['four_way_nodes_mm']
                or not set(quality['small_cluster_violations']) <= set(baseline['small_cluster_violations'])):
            attempt['status'] = 'full_review_refused'
            continue
        attempt['status'] = 'local_improvement'
        chosen = {'attempt': attempt, 'protected_s_unchanged': sorted(protected),
                  'area_gates_passed': area_deviation(attempt['area_shares']) < 1e-10}
        geometry = {'boundary_wkb': boundary.wkb_hex, 'stones': {sid: p.wkb_hex for sid, p in trial.items()},
                    'topology': asdict(topology)}
        (out / f'{style}-extra-small-geometry.json').write_text(
            json.dumps(geometry, default=lambda shape: shape.wkb_hex) + '\n', encoding='utf-8', newline='\n')
        write_preview(boundary, topology, out / f'{style}-extra-small-diagnostic.svg')
        break
    return {'style': style, 'baseline_area_shares': base_shares, 'baseline_quality': baseline,
            'reviewed_donors': [sid for sid, _ in donors[:3]], 'protected_small_board_ids': sorted(protected),
            'attempt_counts': dict(Counter(attempt['status'] for attempt in attempts)), 'chosen': chosen,
            'attempts': attempts}


if __name__ == '__main__':
    sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
    output = Path(sys.argv[2])
    style = sys.argv[3]
    source = {'A': 'A-anchored-geometry.json', 'B': 'B-next-noded-geometry.json'}[style]
    input_layout = json.loads((output / source).read_text(encoding='utf-8'))
    result = try_extra_small(input_layout, output, style)
    (output / f'{style}-extra-small.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n',
                                                     encoding='utf-8', newline='\n')
    print(style, result['attempt_counts'], 'local improvement:', bool(result['chosen']))
