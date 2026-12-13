"""Construct open, shared cuts at the two saved first-P frontiers."""

from dataclasses import asdict
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
from statistics import median
import sys
from time import monotonic

from shapely import from_wkb
from shapely.geometry import LineString, Polygon, box
from shapely.ops import split, unary_union


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from admission import area_constraints, eligibility
from audit import ROOT


AREA_EPS = .001
LENGTH_EPS = .00001
DOMAIN = box(0, 0, 3000, 2000)
# Asymmetric anchor scaffold in the boundary frame, from left to right.
ANCHORS = ((.07, 0), (0, .55), (.22, .89), (.55, 1), (.88, .78), (1, .31), (.88, 0))


def decode(wkb):
    return from_wkb(bytes.fromhex(wkb))


def components(geometry):
    return [part for part in getattr(geometry, 'geoms', (geometry,))
            if part.geom_type == 'Polygon' and part.area > AREA_EPS]


def focus_profile(style):
    records = json.loads((ROOT / 'governance/BASELINE-IDENTITIES.json').read_bytes())['images']
    record = next(row for row in records if row['style_id'] == style)
    profiles = json.loads((ROOT / 'development/records/G0-REF-PROBE/result.json').read_bytes())
    profile = next(row['profile'] for row in profiles if row['requested_mode'] == 'auto'
                   and row['profile']['style_id'] == style)
    assert sha256((ROOT / record['repository_path']).read_bytes()).hexdigest() == record['sha256'] == profile['source_sha256']
    features = profile['feature_distributions']
    pairs = sorted(zip(features['area_fraction'], features['aspect_ratio'], strict=True))
    return record['sha256'], median(aspect for _, aspect in pairs[-max(1, len(pairs) // 4):])


def construct_cut(origin, width, height, handedness):
    # Each of the two curved spans has a single inward bow on the P side.
    points = []
    for i, ((x, y), (next_x, next_y)) in enumerate(zip(ANCHORS, ANCHORS[1:])):
        bend = {1: .035, 3: .065}.get(i, 0.0)
        samples = 16 if bend else 1
        dx, dy = next_x - x, next_y - y
        for step in range(samples):
            t = step / samples
            offset = 4 * bend * t * (1 - t)
            local_x, local_y = x + t * dx + dy * offset, y + t * dy - dx * offset
            points.append((origin + width * (local_x if handedness == 1 else 1 - local_x), height * local_y))
    points.append((origin + width * (ANCHORS[-1][0] if handedness == 1 else 1 - ANCHORS[-1][0]), 0.0))
    return LineString(points)


def evaluate_cut(free, cut, classify, accounted, minimum_piece_area):
    # The same cut creates both sides. Do not clip a proposed P against other stones.
    candidate = Polygon(cut.coords)
    measured = classify('P1', candidate)
    grade, failures = eligibility('P1', candidate, classify)
    failures = list(failures)
    if grade != 'P':
        failures.append('NOT_P')
    if candidate.difference(free).area > AREA_EPS:
        failures.append('CUT_CROSSES_OCCUPIED_OR_OUTSIDE')
    if failures:
        return {'geometry': candidate.wkb_hex, 'cut': cut.wkb_hex, 'measure': asdict(measured.measure),
                'failures': failures, 'grade': grade}
    separated = split(free, cut)
    parts = components(separated)
    matching = [part for part in parts if part.symmetric_difference(candidate).area <= AREA_EPS]
    if len(matching) != 1:
        raise ValueError('Shared cut did not partition one matching P region')
    candidate, = matching
    remaining = [part for part in parts if part is not candidate]
    shared = candidate.boundary.intersection(unary_union([part.boundary for part in remaining]))
    assert cut.difference(shared).length <= LENGTH_EPS
    assert abs(free.area - sum(part.area for part in parts)) <= AREA_EPS
    budget = area_constraints({**accounted, 'P': accounted['P'] + candidate.area},
                              sum(part.area for part in remaining), DOMAIN.area)
    failures.extend(budget['failures'])
    if any(part.area < minimum_piece_area for part in remaining):
        failures.append('REMAINDER_BELOW_MINIMUM_STONE_AREA')
    if len(remaining) > len(components(free)):
        failures.append('CUT_DISCONNECTS_FREE_REGION')
    return {'geometry': candidate.wkb_hex, 'cut': cut.wkb_hex, 'measure': asdict(measured.measure), 'grade': grade,
            'remaining_areas_mm2': sorted(part.area for part in remaining), 'remaining_budget': budget,
            'shared_mm': shared.length, 'shared_reverse_mm': cut.reverse().length,
            'remaining': [part.wkb_hex for part in remaining], 'failures': failures}


def trial(style, classify, minimum_piece_area):
    previous = json.loads((HERE / f'{style}.json').read_bytes())
    small, medium, failed = previous['trace'][:3]
    assert [row['qualified_grade'] for row in (small, medium)] == ['S', 'M']
    assert failed['status'] == 'rejected' and failed['planned_grade'] == 'P'
    rejected = decode(failed['piece_wkb'])
    occupied = [decode(row['piece_wkb']) for row in (small, medium)]
    # This batch covers the stored bottom-edge frontiers only.
    assert abs(rejected.bounds[1] - DOMAIN.bounds[1]) <= LENGTH_EPS
    free = DOMAIN.difference(unary_union(occupied))
    digest, aspect = focus_profile(style)
    seed_side = 1 if rejected.centroid.x < DOMAIN.centroid.x else -1
    normalized = Polygon(construct_cut(0, 1, 1, seed_side).coords).area
    height = sqrt(rejected.area / (normalized * aspect))
    width = height * aspect
    # Start at the rejected mass center, then try one boundary-aligned shelf
    # with room on its outer flank for a minimum-width stone, in both hands.
    shelf = 200 if seed_side == 1 else DOMAIN.bounds[2] - width - 200
    centered = max(0.0, min(DOMAIN.bounds[2] - width, rejected.centroid.x - width / 2))
    options = [(centered, seed_side), (shelf, seed_side), (shelf, -seed_side)]
    accounted = {'S': occupied[0].area, 'M': occupied[1].area, 'P': 0}
    attempts = []
    for origin, handedness in options:
        cut = construct_cut(origin, width, height, handedness)
        row = evaluate_cut(free, cut, classify, accounted, minimum_piece_area)
        attempts.append({'origin_mm': origin, 'handedness': handedness, **row})
        if not row['failures']:
            break
    return {'style': style, 'reference_sha256': digest, 'replayed_seed': previous['seed'],
            'source_failed_face': failed['seed_face'], 'profile_upper_quartile_median_box_aspect': aspect,
            'source_bottom_overlap_mm': rejected.intersection(DOMAIN.boundary).length,
            'source_failed_edges': classify('old', rejected).measure.effective_edge_count,
            'free_area_before_mm2': sorted(part.area for part in components(free)),
            'minimum_piece_area_mm2': minimum_piece_area, 'cut_accepted': not attempts[-1]['failures'],
            'attempts': attempts}


def main():
    sys.path.insert(0, sys.argv[1])
    from natural_stone_studio.core.grading import GradeClassifier

    grader = GradeClassifier()
    minimum_piece_area = min(band.min_length_mm * band.min_effective_width_mm for band in grader.config.bands)
    start = monotonic()
    results = {style: trial(style, grader.classify, minimum_piece_area) for style in ('A', 'B')}
    (HERE / 'construct-seam.json').write_text(json.dumps(results, indent=2) + '\n', encoding='utf-8', newline='\n')
    for style, result in results.items():
        print(style, [(row['measure']['effective_edge_count'], row['grade'], row['failures'])
                      for row in result['attempts']])
    print(f'elapsed_s={monotonic() - start:.3f}')


if __name__ == '__main__':
    main()
