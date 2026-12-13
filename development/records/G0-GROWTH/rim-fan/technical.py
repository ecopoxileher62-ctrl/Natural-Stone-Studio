"""Rebuild the fixed A/B checkpoint topology and round-trip actual diagnostic DXFs."""

from collections import Counter
from hashlib import sha256
import sys

from fan import HERE, RESERVE, area_deviation, area_shares, check_full, read_geometry, write


def inspect(style):
    from natural_stone_studio.core.engine import EngineInput, PavingEngine
    from natural_stone_studio.core.grading import GradeClassifier, measure_stone
    from natural_stone_studio.core.topology import build_shared_seam_topology, validate_closed_regions
    from natural_stone_studio.io_dxf import assign_construction_numbers, audit_paving_dxf, export_paving_dxf
    from natural_stone_studio.paving_review import read_paving_review

    layout = {'A': RESERVE / 'A-edge-wide-geometry.json', 'B': HERE / 'B-calibrated-geometry.json'}[style]
    digest, boundary, stones = read_geometry(layout)
    classifier = GradeClassifier()
    _, saved_boundary, saved = read_geometry(RESERVE / f'{"A-edge-wide" if style == "A" else "B-edge"}-geometry.json')
    assert boundary.wkb_hex == saved_boundary.wkb_hex
    protected = [key for key, polygon in saved.items() if classifier.classify(key, polygon).grade.value == 'S']
    assert all(stones[key].wkb_hex == saved[key].wkb_hex for key in protected)
    if style == 'B':
        # This fixture also contains the two later reservations. Keep the five
        # originally approved small-board shapes unchanged in the same check.
        assert {'G006','G008','G009','G012','RESTORED-S'} <= set(protected)
    topology, quality = check_full(boundary, stones, (PavingEngine, EngineInput),
                                   build_shared_seam_topology, validate_closed_regions)
    areas = area_shares(stones, classifier, boundary.area)
    counts = {key: measure_stone(key, polygon).effective_edge_count for key,polygon in stones.items()}
    geometry_pass = (quality['engine_accepted'] and not quality['closed_errors'] and not quality['four_way_nodes_mm']
                     and not quality['small_cluster_violations'] and area_deviation(areas) < 1e-10)
    path = HERE / f'{style}-6m2-diagnostic.dxf'
    ids = assign_construction_numbers(stones, topology)
    labels = {number: key for key,number in ids.items()}
    dxf = {'passed': False}
    try:
        export_paving_dxf(boundary, stones, path, topology=topology, construction_ids=ids)
        expected = sum(not seam.is_boundary for seam in topology.seams.values())
        structure = audit_paving_dxf(path, expected_internal_seams=expected)
        reopened = read_paving_review(path)
        if set(reopened.numbers.values()) != set(labels):
            raise ValueError('DXF round-trip label set differs from assigned labels')
        deltas = {number: reopened.stones[i].symmetric_difference(stones[labels[number]]).area
                  for i,number in reopened.numbers.items()}
        if len(deltas) != len(stones) or any(area > .01 for area in deltas.values()):
            raise ValueError(f'DXF round-trip changed a labeled stone: {deltas}')
        dxf = {'passed': True, 'structure': structure, 'closed_stone_count': len(reopened.stones),
               'max_stone_area_delta_mm2': max(deltas.values(), default=0.0)}
    except ValueError as exc:
        dxf['error'] = str(exc)
    if path.exists():
        dxf.update(path=path.name, bytes=path.stat().st_size, sha256=sha256(path.read_bytes()).hexdigest())
    report = {'layout_sha256': digest, 'area_shares': areas, 'quality': quality,
              'protected_small_ids': sorted(protected), 'checked_fixture_geometry_area_spacing_passed': geometry_pass,
              'effective_edge_distribution': dict(Counter(counts.values())),
              'over_eight_edges': {key: count for key,count in counts.items() if count > 8},
              'dxf_roundtrip': dxf,
              'production_generation_with_reserved_region_verified': False,
              'formal_120m2_gate_cleared': False}
    write(HERE / f'{style}-technical.json', report)
    print(style, geometry_pass, sorted(counts.values()), dxf)


if __name__ == '__main__':
    sys.path.insert(0, sys.argv[1])
    inspect(sys.argv[2])
