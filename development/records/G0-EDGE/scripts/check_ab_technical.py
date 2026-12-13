"""Full technical check of the repaired current A/B layouts.

Runs the real-contour repair on the repository fixtures, then checks every
product gate that applies to the six square metre samples:

  * effective edges inside the V2.0 §6.2 window (5..8);
  * closed regions, no coverage gap and no overlap;
  * P/M/S area ratio inside the V2.0 §6.4 tolerance;
  * small-board dispersion, including the approved B small boards;
  * the neighbour reservation for the B small-board cluster;
  * a real DXF export and read-back, including the node normalisation and a
    genuine missing-label counterexample.

Usage (from the repository root)::

    python development/records/G0-EDGE/scripts/check_ab_technical.py <candidate-root> <out-dir>
"""

from __future__ import annotations

import json
import sys
import time
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
RECORDS = ROOT / 'development/records/G0-GROWTH'

# The five small boards that PR #38 approved for B, plus the two reserved
# boards that the same batch added.
APPROVED_B_SMALL = ('G006', 'G008', 'G009', 'G012', 'RESTORED-S')
RESERVED_B_SMALL = ('RESERVE-S1', 'RESERVE-S2')

FIXTURES = {
    'A': ('reserve/A-edge-wide-geometry.json', ()),
    'B': ('rim-fan/B-calibrated-geometry.json', APPROVED_B_SMALL),
}


def load_fixture(path):
    data = json.loads(Path(path).read_bytes().replace(b'\r\n', b'\n'))
    from shapely import from_wkb
    boundary = from_wkb(bytes.fromhex(data['boundary_wkb']))
    stones = {key: from_wkb(bytes.fromhex(value)) for key, value in data['stones'].items()}
    return boundary, stones


def neighbour_map(topology):
    pairs = set()
    for seam in topology.seams.values():
        if seam.is_boundary:
            continue
        users = [use.stone_id for use in seam.uses]
        for i in range(len(users)):
            for j in range(i + 1, len(users)):
                a, b = users[i], users[j]
                pairs.add((a, b) if a < b else (b, a))
    neighbours = {}
    for a, b in pairs:
        neighbours.setdefault(a, set()).add(b)
        neighbours.setdefault(b, set()).add(a)
    return neighbours


def check_style(style, candidate_root, out_dir):
    sys.path.insert(0, str(Path(candidate_root).resolve()))
    sys.path.insert(0, str(Path(__file__).resolve().parent))

    from natural_stone_studio.core.grading import GradeClassifier
    from natural_stone_studio.core.semantic_geometry import semantic_edge_count
    from natural_stone_studio.core.topology import build_shared_seam_topology, validate_closed_regions
    from natural_stone_studio.io_dxf import (LAYER_LABEL, assign_construction_numbers,
                                             audit_paving_dxf, export_paving_dxf)
    from natural_stone_studio.paving_review import read_paving_review
    from shapely.ops import unary_union

    import real_contour_repair

    relative, protect = FIXTURES[style]
    boundary, stones = load_fixture(RECORDS / relative)
    topology = build_shared_seam_topology(boundary, stones)
    classifier = GradeClassifier()

    started = time.perf_counter()
    repaired, repair_log = real_contour_repair.repair_layout(
        boundary, stones, topology, min_turn_deg=18.0, retry_turn_deg=30.0, protect=protect)
    elapsed = time.perf_counter() - started
    repaired_topology = build_shared_seam_topology(boundary, repaired)

    def grade_map(stone_set):
        result = {}
        for sid, poly in stone_set.items():
            verdict = classifier.classify(sid, poly)
            result[sid] = verdict.grade.value if verdict.grade is not None else 'U'
        return result

    def area_ratios(stone_set, grades):
        area = {grade: sum(poly.area for sid, poly in stone_set.items() if grades[sid] == grade)
                for grade in ('P', 'M', 'S')}
        total = sum(area.values())
        return ({grade: (area[grade] / total if total else 0.0) for grade in ('P', 'M', 'S')},
                area, total)

    before_grades = grade_map(stones)
    after_grades = grade_map(repaired)
    before_ratios, _, _ = area_ratios(stones, before_grades)
    after_ratios, after_area, after_total = area_ratios(repaired, after_grades)

    edges = {sid: semantic_edge_count(poly) for sid, poly in sorted(repaired.items())}
    before_edges = {sid: semantic_edge_count(poly) for sid, poly in sorted(stones.items())}
    closed = list(validate_closed_regions(boundary, repaired, repaired_topology))
    union = unary_union(list(repaired.values()))
    overlap = sum(poly.area for poly in repaired.values()) - union.area

    neighbours_before = neighbour_map(topology)
    neighbours_after = neighbour_map(repaired_topology)

    small_after = sorted(sid for sid, value in after_grades.items() if value == 'S')
    clustered_small = sorted(
        sid for sid in small_after
        if neighbours_after.get(sid) and
        all(after_grades.get(other) == 'S' for other in neighbours_after[sid]))

    approved_report = {}
    for sid in protect:
        if sid not in repaired:
            approved_report[sid] = {'present': False}
            continue
        approved_report[sid] = {
            'present': True,
            'grade_before': before_grades.get(sid),
            'grade_after': after_grades.get(sid),
            'still_small': after_grades.get(sid) == 'S',
            'edges_before': before_edges.get(sid),
            'edges_after': edges.get(sid),
            'area_mm2_before': round(stones[sid].area, 3),
            'area_mm2_after': round(repaired[sid].area, 3),
            'area_change_pct': round(100 * (repaired[sid].area - stones[sid].area) / stones[sid].area, 4),
            'neighbours_before': sorted(neighbours_before.get(sid, ())),
            'neighbours_after': sorted(neighbours_after.get(sid, ())),
            'neighbour_count_preserved': len(neighbours_before.get(sid, ())) == len(neighbours_after.get(sid, ())),
        }

    # CAD round trip. The shared seams are re-noded on the DXF auditor's
    # six-decimal millimetre grid first: a CAD reader that rebuilds the
    # regions from the written polylines otherwise finds a micro region that
    # has no stone whenever two seams meet at coordinates that differ only in
    # their last floating-point bits. The stone geometry itself is not
    # changed; the maximum area difference is reported.
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    from shapely import union_all
    from shapely.ops import polygonize_full
    from shapely.strtree import STRtree
    quantum = 1e-6
    internal = [seam.geometry for seam in repaired_topology.seams.values() if not seam.is_boundary]
    noded = union_all([boundary.boundary, *internal], grid_size=quantum)
    faces, dangles, cuts, invalid = polygonize_full(noded)
    regions = [region for region in faces.geoms if boundary.covers(region.representative_point())]
    export_set = repaired
    node_area_delta = 0.0
    if len(regions) == len(repaired) and dangles.length <= 1e-5 and cuts.length <= 1e-5 and invalid.length <= 1e-5:
        tree = STRtree(regions)
        export_set = {}
        used = set()
        for sid, poly in repaired.items():
            hits = tree.query(poly.representative_point(), predicate='within')
            if len(hits) != 1 or int(hits[0]) in used:
                export_set = repaired
                break
            used.add(int(hits[0]))
            export_set[sid] = regions[int(hits[0])]
        if export_set is not repaired:
            node_area_delta = max(poly.symmetric_difference(repaired[sid]).area
                                  for sid, poly in export_set.items())
    export_topology = build_shared_seam_topology(boundary, export_set)
    ids = assign_construction_numbers(export_set, export_topology)
    dxf_path = out_dir / f'{style}-6m2-repaired.dxf'
    dxf = {'node_grid_mm': quantum, 'node_region_count': len(regions),
           'node_max_area_delta_mm2': round(node_area_delta, 9),
           'node_dangles_mm': round(dangles.length, 9),
           'node_cuts_mm': round(cuts.length, 9),
           'node_invalid_mm': round(invalid.length, 9)}
    try:
        export_paving_dxf(boundary, export_set, dxf_path, topology=export_topology, construction_ids=ids)
        dxf['audit'] = audit_paving_dxf(dxf_path)
        dxf['bytes'] = dxf_path.stat().st_size
        dxf['sha256'] = sha256(dxf_path.read_bytes()).hexdigest()
        readback = read_paving_review(dxf_path)
        dxf['readback_stones'] = len(readback.stones)
        dxf['readback_numbers'] = len(readback.numbers)
        dxf['readback_passed'] = (len(readback.stones) == len(export_set)
                                  and set(readback.numbers.values()) == set(ids.values()))
        # A genuine missing label must still be rejected.
        import ezdxf
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            bad = Path(tmp) / 'missing-label.dxf'
            drawing = ezdxf.readfile(dxf_path)
            plan = drawing.modelspace()
            entity = next(item for item in plan if item.dxf.layer == LAYER_LABEL)
            removed = entity.dxf.text
            plan.delete_entity(entity)
            drawing.saveas(bad)
            try:
                read_paving_review(bad)
            except ValueError as exc:
                dxf['missing_label_rejected'] = str(exc)
                dxf['removed_label'] = removed
            else:
                dxf['missing_label_rejected'] = None
                raise AssertionError('a genuinely missing label was accepted')
        dxf['passed'] = True
    except ValueError as exc:
        dxf['passed'] = False
        dxf['error'] = str(exc)

    report = {
        'style': style,
        'fixture': relative,
        'elapsed_s': round(elapsed, 3),
        'stone_count': len(repaired),
        'edges_before': dict(sorted(before_edges.items())),
        'edges_after': dict(sorted(edges.items())),
        'over_eight_before': {k: v for k, v in before_edges.items() if v > 8},
        'over_eight_after': {k: v for k, v in edges.items() if v > 8},
        'under_five_after': {k: v for k, v in edges.items() if v < 5},
        'closed_region_errors': closed,
        'coverage_gap_mm2': round(union.symmetric_difference(boundary).area, 9),
        'overlap_mm2': round(overlap, 9),
        'area_ratio_before': {k: round(v, 6) for k, v in before_ratios.items()},
        'area_ratio_after': {k: round(v, 6) for k, v in after_ratios.items()},
        'area_ratio_within_v2_tolerance': {
            'P': 0.30 <= after_ratios['P'] <= 0.40,
            'M': 0.45 <= after_ratios['M'] <= 0.55,
            'S': 0.10 <= after_ratios['S'] <= 0.20,
        },
        'grade_counts_after': {grade: sum(1 for value in after_grades.values() if value == grade)
                               for grade in ('P', 'M', 'S', 'U')},
        'small_boards_after': small_after,
        'clustered_small_boards_after': clustered_small,
        'approved_small_boards': approved_report,
        'reserved_small_boards': {sid: after_grades.get(sid) for sid in RESERVED_B_SMALL},
        'dxf_roundtrip': dxf,
        'repair_log': repair_log,
    }
    geometry = {'boundary_wkb': boundary.wkb_hex,
                'stones': {sid: poly.wkb_hex for sid, poly in sorted(repaired.items())}}
    (out_dir / f'{style}-repaired-geometry.json').write_bytes(
        (json.dumps(geometry, ensure_ascii=False, sort_keys=True) + '\n').encode('utf-8'))
    (out_dir / f'{style}-technical.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    return report


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    candidate_root, out_dir = sys.argv[1], sys.argv[2]
    summary = {}
    for style in ('A', 'B'):
        report = check_style(style, candidate_root, Path(out_dir) / style)
        summary[style] = {key: report[key] for key in (
            'stone_count', 'over_eight_before', 'over_eight_after', 'under_five_after',
            'closed_region_errors', 'coverage_gap_mm2', 'area_ratio_after',
            'area_ratio_within_v2_tolerance', 'clustered_small_boards_after',
            'approved_small_boards')}
        summary[style]['dxf_passed'] = report['dxf_roundtrip'].get('passed')
        print(json.dumps({style: summary[style]}, ensure_ascii=False))


if __name__ == '__main__':
    main()
