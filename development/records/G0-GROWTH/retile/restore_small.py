"""Try restoring the exact proven B small board consumed during cleanup."""

from dataclasses import asdict
import json
from pathlib import Path
import sys

from shapely import from_wkb

from replay import AREA_TOLERANCE, ROOT, area_deviation, area_shares, check_full


def restore(out):
    from natural_stone_studio.core.engine import EngineInput, PavingEngine
    from natural_stone_studio.core.grading import GradeClassifier
    from natural_stone_studio.core.topology import validate_closed_regions
    from natural_stone_studio.core.topology_owner import build_owner_aware_topology
    from natural_stone_studio.reference_paving import write_preview

    layout = json.loads((out / 'B-grade-anchored-geometry.json').read_text(encoding='utf-8'))
    trace = json.loads((ROOT / 'B-area/grade-trace.json').read_text(encoding='utf-8'))
    row = trace[9]
    assert row['qualified_grade'] == 'S'
    small = from_wkb(bytes.fromhex(row['polygon_wkb']))
    boundary = from_wkb(bytes.fromhex(layout['boundary_wkb']))
    stones = {sid: from_wkb(bytes.fromhex(geom)) for sid, geom in layout['stones'].items()}
    donor, recovered_id = 'G013', 'RESTORED-S'
    host = stones[donor]
    if small.difference(host).area > AREA_TOLERANCE:
        raise ValueError('The original S shape must be inside its archived host')
    remainder = host.difference(small)
    local = {'source_commit_index': 10, 'source_grade': row['qualified_grade'], 'host': donor,
             'small_area_mm2': small.area, 'remainder_type': remainder.geom_type,
             'small_wkb': small.wkb_hex, 'remainder_wkb': remainder.wkb_hex}
    classifier = GradeClassifier()
    if remainder.geom_type != 'Polygon' or not remainder.is_valid or remainder.interiors:
        local['accepted'] = False
        local['reason'] = 'The original small stone would leave a disconnected or perforated host.'
        return local
    trial = {**stones, donor: remainder, recovered_id: small}
    small_grade = classifier.classify(recovered_id, small)
    donor_grade = classifier.classify(donor, remainder)
    local['local_checks'] = [asdict(grade) for grade in (small_grade, donor_grade)]
    if not small_grade.valid or not donor_grade.valid:
        local['accepted'] = False
        local['reason'] = 'At least one piece fails the unchanged stone geometry gate.'
        return local
    full_args = ((PavingEngine, EngineInput), build_owner_aware_topology, validate_closed_regions)
    _, baseline = check_full(boundary, stones, *full_args)
    topology, quality = check_full(boundary, trial, *full_args)
    local.update(baseline=baseline, full_review=quality,
                 baseline_area_shares=area_shares(stones, classifier, boundary.area),
                 final_area_shares=area_shares(trial, classifier, boundary.area))
    approved = (
        set(quality['hard_errors']) <= set(baseline['hard_errors'])
        and not quality['closed_errors'] and not quality['four_way_nodes_mm']
        and area_deviation(local['final_area_shares']) < area_deviation(local['baseline_area_shares'])
    )
    local['accepted'] = approved
    if approved:
        restored = {'boundary_wkb': boundary.wkb_hex, 'stones': {sid: p.wkb_hex for sid, p in trial.items()},
                    'topology': asdict(topology)}
        (out / 'B-restored-geometry.json').write_text(json.dumps(restored, default=lambda shape: shape.wkb_hex) + '\n',
                                                      encoding='utf-8', newline='\n')
        write_preview(boundary, topology, out / 'B-restored-diagnostic.svg')
    return local


if __name__ == '__main__':
    sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
    output = Path(sys.argv[2])
    result = restore(output)
    (output / 'B-restored.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n',
                                          encoding='utf-8', newline='\n')
    print('Exact S restoration accepted:', result['accepted'])
