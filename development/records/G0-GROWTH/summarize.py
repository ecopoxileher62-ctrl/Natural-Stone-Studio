"""Compare actual saved candidate geometry and locate unmet gates before shaping."""

from collections import defaultdict
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sys

from shapely import from_wkb


def load(folder, filename):
    return json.loads((folder / filename).read_text(encoding='utf-8'))


def measure(stones, boundary, classifier):
    failed = []
    shares = defaultdict(float)
    for stone_id, raw in sorted(stones.items()):
        polygon = from_wkb(bytes.fromhex(raw))
        result = classifier.classify(stone_id, polygon)
        share_key = result.grade.value if result.valid else 'unqualified'
        shares[share_key] += polygon.area / boundary.area
        if result.valid:
            continue
        failed.append({
            'stone_id': stone_id, 'reasons': result.reasons,
            'center_mm': list(polygon.representative_point().coords)[0],
            'boundary_contact_mm': polygon.boundary.intersection(boundary.boundary).length,
            'measure': asdict(result.measure),
        })
    return dict(shares), failed


def measure_trial(path, report, classifier):
    layout = load(path, 'geometry.json')
    boundary = from_wkb(bytes.fromhex(layout['boundary_wkb']))
    raw_shares, raw_failures = measure(layout['raw_stones'], boundary, classifier)
    final_shares, final_failures = measure(layout['shaped_stones'], boundary, classifier)
    engine_failures = sorted(issue['code'] for issue in report['issues'] if issue['severity'] == 'HARD_ERROR')
    measured_failures = sorted(f'GRADE:{row["stone_id"]}:{reason}' for row in final_failures for reason in row['reasons'])
    assert engine_failures == measured_failures
    area_mix_passed = all(low <= final_shares.get(grade, 0.0) <= high
                          for grade, low, high in (('P', .30, .40), ('M', .45, .55), ('S', .10, .20)))
    return {
        'hard_errors': len(engine_failures), 'raw_area_shares': raw_shares, 'final_area_shares': final_shares,
        'raw_failures': raw_failures, 'final_failures': final_failures,
        'raw_matches_final_wkb': layout['raw_stones'] == layout['shaped_stones'],
        'area_mix_passed': area_mix_passed,
        'formal_run_allowed': report['engine_accepted'] and area_mix_passed and not report['closed_region_errors'],
    }


def summarize(root, classifier):
    result = {}
    for style in ('A', 'B'):
        paths = {mode: root / f'{style}-{mode}' for mode in ('baseline', 'vector', 'guard', 'boundary')}
        reports = {mode: load(path, 'report.json') for mode, path in paths.items()}
        for mode, path in paths.items():
            saved = (path / 'geometry.json').read_bytes()
            # Git may normalize text when checked out on Windows.
            assert sha256(saved.replace(b'\r\n', b'\n')).hexdigest() == reports[mode]['geometry_sha256']
        baseline, vector = reports['baseline'], reports['vector']
        assert baseline['geometry_sha256'] == vector['geometry_sha256']
        for key in ('engine_accepted', 'notch_calls', 'closed_region_errors', 'issues', 'shaper_warnings'):
            assert baseline[key] == vector[key], (style, key)
        result[style] = {
            'notch_vector_equivalent_geometry_and_gate': True,
            'baseline_hard_errors': baseline['issue_counts'].get('HARD_ERROR', 0),
            **{mode: measure_trial(paths[mode], reports[mode], classifier) for mode in ('guard', 'boundary')},
        }
    return result


if __name__ == '__main__':
    sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
    from natural_stone_studio.core.grading import GradeClassifier

    root = Path(__file__).resolve().parent
    result = summarize(root, GradeClassifier())
    (root / 'comparison.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')
    for style, row in result.items():
        for mode in ('guard', 'boundary'):
            trial = row[mode]
            print(style, mode, trial['hard_errors'], trial['raw_matches_final_wkb'], trial['formal_run_allowed'])
