"""Locate losses in target, committed and exported grades and audit boundary remnants."""

from collections import Counter, defaultdict
from dataclasses import asdict
import json
from pathlib import Path
import sys

from shapely import from_wkb
from shapely.geometry import Point

from summarize import load, measure_trial


def phase_trace(trace, area):
    planned = Counter(row['planned'] for row in trace)
    accepted = defaultdict(float)
    changes = Counter()
    for row in trace:
        grade = row['qualified_grade'] or 'unqualified'
        changes[f'{row["planned"]}->{grade}'] += 1
        accepted[grade] += row['area_mm2'] / area
    if abs(sum(accepted.values()) - 1.0) > 1e-8:
        raise ValueError('Committed region area differs from input area')
    return {'planned_counts': planned, 'commit_area_shares': dict(accepted), 'planned_to_qualified': changes}


def audit_merges(folder, target, classifier):
    layout = load(folder, 'geometry.json')
    stones = {key: from_wkb(bytes.fromhex(value)) for key, value in layout['raw_stones'].items()}
    fragment = stones[target]
    outcome = []
    for key, neighbor in stones.items():
        if key == target:
            continue
        shared = fragment.boundary.intersection(neighbor.boundary).length
        if shared <= 1e-6:
            continue
        union = fragment.union(neighbor)
        record = {'neighbor_id': key, 'shared_mm': shared, 'union_type': union.geom_type}
        if union.geom_type == 'Polygon' and union.is_valid:
            grade = classifier.classify(key, union)
            record.update(reasons=grade.reasons, measure=asdict(grade.measure), holes=len(union.interiors))
        outcome.append(record)
    return {'target': target, 'neighbors': outcome}


def trace_small_stones(trace, layout, classifier):
    stages = {stage: {key: from_wkb(bytes.fromhex(wkb)) for key, wkb in layout[stage].items()}
              for stage in ('raw_stones', 'shaped_stones')}
    grade_maps = {}
    for stage, stones in stages.items():
        grades = {key: classifier.classify(key, stone) for key, stone in stones.items()}
        grade_maps[stage] = {key: grade.grade.value if grade.valid else 'unqualified' for key, grade in grades.items()}
    result = []
    for index, row in enumerate(trace, 1):
        if row['qualified_grade'] != 'S':
            continue
        outline = from_wkb(bytes.fromhex(row['polygon_wkb']))
        stages_out = {}
        for stage, stones in stages.items():
            overlap = {key: outline.intersection(stone).area for key, stone in stones.items()}
            if abs(sum(overlap.values()) - outline.area) > .001:
                raise ValueError(f'Area conservation failed for planned small stone {index} at {stage}')
            stages_out[stage] = [
                {'stone_id': key, 'grade': grade_maps[stage][key], 'area_fraction': area / outline.area}
                for key, area in sorted(overlap.items()) if area > .001
            ]
        result.append({'commit_index': index, 'area_mm2': outline.area, 'center_mm': row['center_mm'], **stages_out})
    return result


def replay_a_union(root):
    from natural_stone_studio.core.engine import EngineInput, PavingEngine
    from natural_stone_studio.core.topology_owner import build_owner_aware_topology

    path = root / 'A-guard'
    layout = load(path, 'geometry.json')
    boundary = from_wkb(bytes.fromhex(layout['boundary_wkb']))
    stones = {key: from_wkb(bytes.fromhex(value)) for key, value in layout['raw_stones'].items()}
    fragment, donor = 'G001', 'G003'
    stones[donor] = stones[donor].union(stones.pop(fragment))
    topology = build_owner_aware_topology(boundary, stones)
    adjacency = tuple(sorted({tuple(sorted(use.stone_id for use in seam.uses))
                             for seam in topology.seams.values() if not seam.is_boundary and len(seam.uses) == 2}))
    evaluated = PavingEngine().validate_and_commit(EngineInput(boundary, stones, adjacency=adjacency, topology=topology))
    node_owners = defaultdict(set)
    for seam in topology.seams.values():
        for node in (seam.geometry.coords[0], seam.geometry.coords[-1]):
            if boundary.boundary.distance(Point(node)) > 1e-5:
                node_owners[tuple(round(value, 5) for value in node)].update(use.stone_id for use in seam.uses)
    report = evaluated.report
    replay = {
        'merged_ids': [fragment, donor], 'accepted': evaluated.accepted,
        'hard_errors': [asdict(issue) for issue in report.hard_errors],
        'missing_mm2': report.missing_area_mm2, 'overlap_mm2': report.overlap_area_mm2,
        'interior_four_way_nodes_mm': [point for point, owners in node_owners.items() if len(owners) >= 4],
        'boundary_wkb': layout['boundary_wkb'], 'stones': {key: value.wkb_hex for key, value in stones.items()},
        'topology': asdict(topology),
    }
    (root / 'A-guard-union-replay.json').write_text(json.dumps(replay, ensure_ascii=False, indent=2,
                                                           default=lambda value: value.wkb_hex) + '\n',
                                                   encoding='utf-8', newline='\n')


def audit(root, classifier):
    result = {}
    for style, target in (('A', 'G001'), ('B', 'G010')):
        result[style] = {'diagnose_guard_remnant': audit_merges(root / f'{style}-guard', target, classifier)}
        for mode in ('area', 'area-plan'):
            path = root / f'{style}-{mode}'
            report = load(path, 'report.json')
            trace = load(path, 'grade-trace.json')
            result[style][mode] = {
                'scheduler': phase_trace(trace, 6_000_000),
                'final_trial': measure_trial(path, report, classifier),
                'small_stone_trace': trace_small_stones(trace, load(path, 'geometry.json'), classifier),
            }
    return result


if __name__ == '__main__':
    sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
    from natural_stone_studio.core.grading import GradeClassifier

    root = Path(__file__).resolve().parent
    result = audit(root, GradeClassifier())
    out = root / 'area-comparison.json'
    out.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')
    if len(sys.argv) > 2 and sys.argv[2] == '--replay-a':
        replay_a_union(root)
