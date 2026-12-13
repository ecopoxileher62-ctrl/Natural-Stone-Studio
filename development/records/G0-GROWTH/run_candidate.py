"""Run an isolated 0.8.6 candidate against a pinned current reference profile."""

import argparse
from collections import Counter
from dataclasses import asdict, replace
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
import shapely
from shapely.geometry import Polygon, box


ROOT = Path(__file__).resolve().parents[3]
SEEDS = {'A': 1022, 'B': 1020}


def vector_notches(geometry, hull=None):
    hull = geometry.convex_hull if hull is None else hull
    pockets = hull.difference(geometry)
    parts = pockets.geoms if hasattr(pockets, 'geoms') else (pockets,)
    area = geometry.area
    threshold_depth = max(65.0, 0.07 * area ** 0.5)
    boundary = hull.boundary
    count = 0
    for pocket in parts:
        if pocket.geom_type != 'Polygon' or pocket.area < 0.012 * area:
            continue
        vertices = shapely.points(np.asarray(pocket.exterior.coords)[:-1])
        if np.max(shapely.distance(boundary, vertices), initial=0.0) < threshold_depth:
            continue
        if pocket.boundary.intersection(boundary).length >= 120.0:
            count += 1
    return count


def check_notch_equivalence(original):
    cases = 0
    for width in (119.0, 120.0, 121.0, 180.0, 250.0):
        for depth in (64.0, 65.0, 66.0, 110.0, 150.0):
            geometry = box(0, 0, 600, 450).difference(box(220, 450 - depth, 220 + width, 450))
            if original(geometry) != vector_notches(geometry, geometry.convex_hull):
                raise AssertionError(f'Notch count differed at width={width}, depth={depth}')
            cases += 1
    for geometry in (box(0, 0, 600, 450), Polygon([(0, 0), (600, 0), (300, 450)]),
                     box(0, 0, 600, 450).difference(box(200, 100, 400, 350)),
                     box(0, 0, 600, 450).difference(box(100, 250, 250, 450).union(box(350, 250, 550, 450)))):
        assert original(geometry) == vector_notches(geometry)
        cases += 1
    return cases


def load_bound_profile(style, preset_module):
    records = json.loads((ROOT / 'governance/BASELINE-IDENTITIES.json').read_text(encoding='utf-8'))['images']
    row = next(item for item in records if item['style_id'] == style)
    image_path = ROOT / row['repository_path']
    image = image_path.read_bytes()
    results = json.loads((ROOT / 'development/records/G0-REF-PROBE/result.json').read_text(encoding='utf-8'))
    profile = next(item['profile'] for item in results
                   if item['requested_mode'] == 'auto' and item['profile']['style_id'] == style)
    if sha256(image).hexdigest() != row['sha256'] or profile['source_sha256'] != row['sha256']:
        raise ValueError('Profile and repository original are not the same identity')
    config = preset_module.GlobalGraphConfig(random_seed=SEEDS[style])
    preset = preset_module.PavingStylePreset(style, image_path.name, image, profile, config)
    return preset_module.resolve_generation_preset(preset, approve_custom_reference=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source_root', type=Path)
    parser.add_argument('style', choices=SEEDS)
    parser.add_argument('mode', choices=('baseline', 'vector', 'guard', 'boundary', 'area', 'area-plan'))
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.source_root.resolve()))
    from natural_stone_studio.core import global_graph_generator, semantic_geometry, style_preset
    from natural_stone_studio.core.topology import validate_closed_regions
    from natural_stone_studio.reference_paving import generate_reference_candidate, write_preview

    cases = check_notch_equivalence(semantic_geometry.substantial_notch_count)
    preset = load_bound_profile(args.style, style_preset)
    area_mode = args.mode in ('area', 'area-plan')
    if args.mode in ('guard', 'boundary') or area_mode:
        from growth_guard import install
        from natural_stone_studio.core.grading import GradeClassifier, GradingConfig

        bands = GradingConfig().bands
        width_floors = {band.min_effective_width_mm for band in bands}
        aspect_caps = {band.max_aspect_ratio for band in bands}
        if len(width_floors) != 1 or len(aspect_caps) != 1:
            raise ValueError('Trial assumes common width and aspect constraints across grade bands')
        install(global_graph_generator, width_floors.pop(), boundary_first=args.mode == 'boundary',
                grade_classifier=GradeClassifier() if area_mode else None, planned_grades=args.mode == 'area-plan')
        preset = replace(preset, config=replace(
            preset.config, max_aspect_ratio=min(preset.config.max_aspect_ratio, aspect_caps.pop()),
        ))
    target = global_graph_generator.substantial_notch_count if args.mode == 'baseline' else vector_notches
    calls = 0
    elapsed = 0.0

    def measured(*values):
        nonlocal calls, elapsed
        start = perf_counter()
        result = target(*values)
        elapsed += perf_counter() - start
        calls += 1
        return result

    global_graph_generator.substantial_notch_count = measured
    boundary = box(0, 0, 3000, 2000)
    start = perf_counter()
    generated, shaped, topology, result = generate_reference_candidate(boundary, preset.profile, config=preset.config)
    total = perf_counter() - start
    args.output.mkdir(parents=True, exist_ok=True)
    validation = result.report
    issues = [asdict(issue) for issue in validation.issues]
    closed = list(validate_closed_regions(boundary, shaped.stones, topology))
    geometry = {
        'boundary_wkb': boundary.wkb_hex,
        'raw_stones': {key: value.wkb_hex for key, value in generated.stones.items()},
        'shaped_stones': {key: value.wkb_hex for key, value in shaped.stones.items()},
        'topology': asdict(topology),
        'stone_centers_mm': {key: list(value.representative_point().coords)[0] for key, value in shaped.stones.items()},
    }
    geometry_bytes = (json.dumps(geometry, default=lambda value: value.wkb_hex, sort_keys=True) + '\n').encode()
    (args.output / 'geometry.json').write_bytes(geometry_bytes)
    if area_mode:
        trace = global_graph_generator.diagnostic_grade_trace
        (args.output / 'grade-trace.json').write_text(json.dumps(trace, indent=2) + '\n',
                                                    encoding='utf-8', newline='\n')
    write_preview(boundary, topology, args.output / 'diagnostic.svg')
    report = {
        'style': args.style, 'seed': generated.seed, 'mode': args.mode,
        'source_sha256': preset.profile['source_sha256'], 'boundary_mm': list(boundary.bounds),
        'numpy': np.__version__, 'shapely': shapely.__version__, 'geos': shapely.geos_version_string,
        'synthetic_notch_cases_passed': cases, 'elapsed_s': total, 'notch_calls': calls, 'notch_elapsed_s': elapsed,
        'stone_count': len(shaped.stones), 'seam_count': len(topology.seams), 'engine_accepted': result.accepted,
        'closed_region_errors': closed, 'overlap_mm2': validation.overlap_area_mm2,
        'missing_mm2': validation.missing_area_mm2, 'issues': issues,
        'generator_warnings': generated.warnings, 'shaper_warnings': shaped.warnings,
        'geometry_sha256': sha256(geometry_bytes).hexdigest(),
        'issue_counts': dict(Counter(issue['severity'] for issue in issues)),
    }
    (args.output / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n',
                                           encoding='utf-8', newline='\n')
    print(json.dumps(report, ensure_ascii=True))


if __name__ == '__main__':
    main()
