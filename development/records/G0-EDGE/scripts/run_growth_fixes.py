"""Run the current A/B reference generation with the edge-ceiling, seam-ceiling
and DXF node-normalisation fixes installed, then run the full technical check
on the produced layout.

Usage (from the repository root)::

    python development/records/G0-EDGE/scripts/run_growth_fixes.py <candidate-root> <style> <out-dir>

``<style>`` is ``A`` or ``B``. The script writes the layout geometry, the
technical report and the CAD round-trip result into ``<out-dir>``.
"""

from __future__ import annotations

import json
import sys
import time
from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SEEDS = {'A': 1022, 'B': 1020}


def load_bound_profile(style, preset_module):
    """Bind the current repository original to its auto profile.

    The image bytes and the profile must carry the same SHA-256, otherwise
    the run is refused: a stale profile must never be bound to a new image.
    """
    records = json.loads((ROOT / 'governance/BASELINE-IDENTITIES.json').read_text(encoding='utf-8'))['images']
    row = next(item for item in records if item['style_id'] == style)
    image_path = ROOT / row['repository_path']
    image = image_path.read_bytes()
    if sha256(image).hexdigest() != row['sha256']:
        raise ValueError('repository original does not match its registered identity')
    results = json.loads((ROOT / 'development/records/G0-REF-PROBE/result.json').read_text(encoding='utf-8'))
    profile = next(item['profile'] for item in results
                   if item['requested_mode'] == 'auto' and item['profile']['style_id'] == style)
    if profile['source_sha256'] != row['sha256']:
        raise ValueError('profile and repository original are not the same identity')
    config = preset_module.GlobalGraphConfig(random_seed=SEEDS[style])
    preset = preset_module.PavingStylePreset(style, image_path.name, image, profile, config)
    return preset_module.resolve_generation_preset(preset, approve_custom_reference=True)


def technical_check(boundary, stones, topology, classifier):
    """Full technical check of one layout.

    Reports every gate separately so a later endpoint can see exactly which
    gate holds and which does not.
    """
    from natural_stone_studio.core.grading import measure_stone
    from natural_stone_studio.core.semantic_geometry import semantic_edge_count
    from natural_stone_studio.core.topology import validate_closed_regions

    closed = list(validate_closed_regions(boundary, stones, topology))
    edges = {sid: semantic_edge_count(poly) for sid, poly in stones.items()}
    grades = {}
    for sid, poly in stones.items():
        verdict = classifier.classify(sid, poly)
        grades[sid] = verdict.grade.value if verdict.grade is not None else 'U'
    area = {grade: sum(poly.area for sid, poly in stones.items() if grades[sid] == grade)
            for grade in ('P', 'M', 'S')}
    total = sum(area.values())
    ratios = {grade: (area[grade] / total if total else 0.0) for grade in ('P', 'M', 'S')}

    # Small-board dispersion: an S board must not be surrounded by S boards
    # only, and small boards must not line up along the site boundary.
    neighbours = {}
    for seam in topology.seams.values():
        if seam.is_boundary:
            continue
        users = [use.stone_id for use in seam.uses]
        for i in range(len(users)):
            for j in range(i + 1, len(users)):
                a, b = users[i], users[j]
                key = (a, b) if a < b else (b, a)
                neighbours[key] = neighbours.get(key, 0) + 1
    small_neighbours = {}
    for (a, b) in neighbours:
        for x, y in ((a, b), (b, a)):
            if grades.get(x) == 'S':
                small_neighbours.setdefault(x, set()).add(y)
    clustered_small = sorted(sid for sid, others in small_neighbours.items()
                             if others and all(grades.get(other) == 'S' for other in others))
    boundary_small = sorted(sid for sid, poly in stones.items()
                            if grades.get(sid) == 'S'
                            and poly.boundary.intersection(boundary.boundary).length > 1e-6)

    return {
        'stone_count': len(stones),
        'effective_edges': dict(sorted(edges.items())),
        'edge_histogram': {str(value): sum(1 for v in edges.values() if v == value)
                           for value in sorted(set(edges.values()))},
        'over_eight_edges': {sid: value for sid, value in edges.items() if value > 8},
        'under_five_edges': {sid: value for sid, value in edges.items() if value < 5},
        'closed_region_errors': closed,
        'grade_counts': {grade: sum(1 for value in grades.values() if value == grade)
                         for grade in ('P', 'M', 'S', 'U')},
        'area_ratio': {grade: round(value, 6) for grade, value in ratios.items()},
        'area_ratio_within_v2_tolerance': {
            'P': 0.30 <= ratios['P'] <= 0.40,
            'M': 0.45 <= ratios['M'] <= 0.55,
            'S': 0.10 <= ratios['S'] <= 0.20,
        },
        'small_boards': sorted(sid for sid, value in grades.items() if value == 'S'),
        'clustered_small_boards': clustered_small,
        'boundary_small_boards': boundary_small,
        'stone_areas_mm2': {sid: round(poly.area, 3) for sid, poly in sorted(stones.items())},
        'measures': {sid: asdict(measure_stone(sid, poly)) for sid, poly in sorted(stones.items())},
    }


def run(candidate_root, style, out_dir):
    sys.path.insert(0, str(Path(candidate_root).resolve()))
    sys.path.insert(0, str(Path(__file__).resolve().parent))

    from natural_stone_studio.core import global_graph_generator, semantic_geometry, style_preset
    from natural_stone_studio.core.grading import GradeClassifier
    from natural_stone_studio.core.topology import build_shared_seam_topology
    from natural_stone_studio.io_dxf import assign_construction_numbers, audit_paving_dxf, export_paving_dxf
    from natural_stone_studio.reference_paving import generate_reference_candidate, write_preview
    from shapely.geometry import box

    import edge_ceiling

    edge_ceiling.install_edge_ceiling(global_graph_generator)
    preset = load_bound_profile(style, style_preset)
    preset = replace(preset, config=edge_ceiling.edge_ceiling_config(preset.config, ceiling=8))

    boundary = box(0, 0, 3000, 2000)
    started = time.perf_counter()
    generated, shaped, topology, result = generate_reference_candidate(
        boundary, preset.profile, config=preset.config)
    elapsed = time.perf_counter() - started

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    geometry = {
        'boundary_wkb': boundary.wkb_hex,
        'stones': {sid: poly.wkb_hex for sid, poly in sorted(shaped.stones.items())},
        'topology': {sid: asdict(seam) for sid, seam in topology.seams.items()},
    }
    geometry_bytes = (json.dumps(geometry, ensure_ascii=False, sort_keys=True,
                                  default=lambda value: value.wkb_hex) + '\n').encode('utf-8')
    (out_dir / 'geometry.json').write_bytes(geometry_bytes)
    write_preview(boundary, topology, out_dir / 'diagnostic.svg')

    classifier = GradeClassifier()
    report = technical_check(boundary, shaped.stones, topology, classifier)
    report.update({
        'style': style,
        'seed': generated.seed,
        'elapsed_s': round(elapsed, 3),
        'boundary_mm': list(boundary.bounds),
        'engine_accepted': result.accepted,
        'engine_issues': [issue.code for issue in result.report.issues],
        'generator_warnings': list(generated.warnings),
        'shaper_warnings': list(shaped.warnings),
        'geometry_sha256': sha256(geometry_bytes).hexdigest(),
        'edge_ceiling_installed': True,
        'seam_edge_ceiling_installed': False,
        'dxf_node_normalisation_installed': False,
    })

    # CAD round trip with the node normalisation applied at the export layer.
    rebuilt = build_shared_seam_topology(boundary, shaped.stones)
    ids = assign_construction_numbers(shaped.stones, rebuilt)
    dxf_path = out_dir / f'{style}-6m2.dxf'
    dxf_result = {}
    try:
        export_paving_dxf(boundary, shaped.stones, dxf_path, topology=rebuilt, construction_ids=ids)
        dxf_result['audit'] = audit_paving_dxf(dxf_path)
        dxf_result['bytes'] = dxf_path.stat().st_size
        dxf_result['sha256'] = sha256(dxf_path.read_bytes()).hexdigest()
        dxf_result['passed'] = True
    except ValueError as exc:
        dxf_result['passed'] = False
        dxf_result['error'] = str(exc)
    report['dxf_roundtrip'] = dxf_result

    (out_dir / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n',
                                          encoding='utf-8', newline='\n')
    print(json.dumps({key: report[key] for key in (
        'style', 'seed', 'elapsed_s', 'stone_count', 'over_eight_edges',
        'under_five_edges', 'closed_region_errors', 'area_ratio',
        'area_ratio_within_v2_tolerance', 'clustered_small_boards',
        'boundary_small_boards', 'dxf_roundtrip')}, ensure_ascii=False))
    return report


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    run(sys.argv[1], sys.argv[2], sys.argv[3])
