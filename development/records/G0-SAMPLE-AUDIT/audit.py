"""Read WorkBuddy's saved geometries and independently audit area and pins."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[3]
EDGE = ROOT / 'development/records/G0-EDGE'
PINNED_SAMPLE = '9e6af95d5dac0fd14f2473e31501ca612927e4bb'
PINS = ('G006', 'G008', 'G009', 'G012', 'RESTORED-S')


def read_geometry(raw, from_wkb):
    payload = json.loads(raw)
    boundary = from_wkb(bytes.fromhex(payload['boundary_wkb']))
    stones = {key: from_wkb(bytes.fromhex(value)) for key, value in payload['stones'].items()}
    return boundary, stones


def audit(source):
    sys.path[:0] = [str(EDGE / 'scripts'), str(source.resolve())]
    from shapely import from_wkb
    from natural_stone_studio.core.grading import GradeClassifier
    from natural_stone_studio.core.semantic_geometry import semantic_edge_count
    from sample_contract import grade_areas

    classifier = GradeClassifier()
    outputs = {}
    path_map = {'A-large': '120/A-120m2-geometry.json', 'B-large': '120/B-120m2-geometry.json',
                'A-small': 'A/A-repaired-geometry.json', 'B-small': 'B/B-repaired-geometry.json'}
    for label, rel in path_map.items():
        raw = (EDGE / rel).read_bytes().replace(b'\r\n', b'\n')
        boundary, stones = read_geometry(raw, from_wkb)
        grades = grade_areas(boundary, stones, classifier.classify)
        reasons = Counter(reason for values in grades.pop('unqualified_stone_reasons').values() for reason in values)
        side_counts = Counter(semantic_edge_count(stone) for stone in stones.values())
        ratio = (EDGE / f'120/{label[0]}-120m2-report.json') if label.endswith('large') else None
        archived = json.loads(ratio.read_text(encoding='utf-8'))['area_ratio'] if ratio else None
        outputs[label] = {'source_path': rel, 'geometry_sha256_lf': sha256(raw).hexdigest(),
                          'actual_bounds_mm': list(boundary.bounds), 'area_m2': boundary.area / 1e6,
                          'stone_count': len(stones), 'effective_edge_histogram': dict(sorted(side_counts.items())),
                          'strict_area_report': grades, 'unqualified_reason_counts': reasons,
                          'archived_area_ratio': archived}
    path = 'development/records/G0-GROWTH/rim-fan/B-calibrated-geometry.json'
    prior = subprocess.check_output(['git', 'show', f'{PINNED_SAMPLE}:{path}'], cwd=ROOT, timeout=10)
    _, before = read_geometry(prior, from_wkb)
    _, after = read_geometry((EDGE / path_map['B-small']).read_bytes(), from_wkb)
    outputs['b_pinned_small_boards'] = {
        key: {'exact_wkb_preserved': before[key].wkb == after[key].wkb,
              'symmetric_difference_mm2': before[key].symmetric_difference(after[key]).area,
              'pinned_effective_edges': semantic_edge_count(before[key]),
              'repaired_effective_edges': semantic_edge_count(after[key]),
              'grade_valid_now': classifier.classify(key, after[key]).valid}
        for key in PINS
    }
    return outputs


if __name__ == '__main__':
    result = audit(Path(sys.argv[1]))
    output = Path(__file__).with_name('verification.json')
    output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')
    for label, report in result.items():
        if 'area_m2' in report:
            print(label, report['area_m2'], report['strict_area_report']['area_ratio'])
        else:
            print(label, sum(entry['exact_wkb_preserved'] for entry in report.values()), '/', len(report))
