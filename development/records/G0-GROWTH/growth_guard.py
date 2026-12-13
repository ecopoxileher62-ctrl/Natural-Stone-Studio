"""Apply a one-function finalization experiment in the audit worker only."""

import inspect


CHANGES = (
    (
        '''            _, current_short = _stock_dimensions(geom)
            needs_edges = current_edges < cfg.minimum_semantic_edges
            current_major, _ = _stock_dimensions(geom)
            current_effective_width = geom.area / max(current_major, 1e-9)
            needs_short = current_short < cfg.stock_min_short_mm - 1e-6
            needs_effective = (cfg.factory_min_effective_width_mm is not None
                               and current_effective_width < cfg.factory_min_effective_width_mm - 1e-6)
            if not (needs_edges or needs_short or needs_effective):''',
        '''            current_major, current_short = _stock_dimensions(geom)
            needs_edges = current_edges < cfg.minimum_semantic_edges
            current_effective_width = geom.area / max(current_major, 1e-9)
            needs_short = current_short < cfg.stock_min_short_mm - 1e-6
            needs_effective = current_effective_width < diagnostic_width_floor - 1e-6
            needs_aspect = current_major / max(current_effective_width, 1e-9) > cfg.max_aspect_ratio + 1e-6
            if not (needs_edges or needs_short or needs_effective or needs_aspect):''',
    ),
    (
        '''                    _, short_side = _stock_dimensions(merged)
                    score += max(0, cfg.minimum_semantic_edges-edge_count) * 2.5
                    score += max(0, cfg.stock_min_short_mm-short_side) / max(cfg.stock_min_short_mm,1.0) * 5.0
                    candidate_major, _ = _stock_dimensions(merged)
                    candidate_effective = merged.area / max(candidate_major, 1e-9)
                    if cfg.factory_min_effective_width_mm is not None:
                        score += max(0, cfg.factory_min_effective_width_mm-candidate_effective) / max(cfg.factory_min_effective_width_mm,1.0) * 5.0''',
        '''                    candidate_major, short_side = _stock_dimensions(merged)
                    score += max(0, cfg.minimum_semantic_edges-edge_count) * 2.5
                    score += max(0, cfg.stock_min_short_mm-short_side) / max(cfg.stock_min_short_mm,1.0) * 5.0
                    candidate_effective = merged.area / max(candidate_major, 1e-9)
                    candidate_aspect = candidate_major / max(candidate_effective, 1e-9)
                    score += max(0.0, diagnostic_width_floor-candidate_effective) / diagnostic_width_floor * 5.0''',
    ),
    (
        '''                    if needs_effective and cfg.factory_min_effective_width_mm is not None and candidate_effective >= cfg.factory_min_effective_width_mm:
                        score -= 2.0''',
        '''                    if needs_effective and candidate_effective >= diagnostic_width_floor:
                        score -= 2.0
                    if needs_aspect and candidate_aspect <= cfg.max_aspect_ratio:
                        score -= 2.0''',
    ),
)


AREA_CHANGES = (
    (
        '    balanced = False\n',
        '''    balanced = cfg.area_grading
    processed_area = 0.0
    accounted = {grade: 0.0 for grade in ('P', 'M', 'S')}
    area_targets = {'P': cfg.area_ratio_p, 'M': cfg.area_ratio_m, 'S': cfg.area_ratio_s}
''',
    ),
    (
        '''        target_grade = None
        target = cfg.target_stone_area_m2 * 1_000_000
        target*=rng.uniform(1-cfg.area_jitter,1+cfg.area_jitter)''',
        '''        target_grade = _choose_next_area_grade(
            boundary_area=boundary.area, processed_area=processed_area,
            accounted=accounted, area_targets=area_targets, cfg=cfg)
        target = _target_area(target_grade, cfg, rng)''',
    ),
    (
        '''        if balanced:
            processed_area += geom.area
            measured_grade = _measure_grade(geom)
            if measured_grade:
                accounted[measured_grade] += geom.area''',
        '''        if balanced:
            processed_area += geom.area
            verdict = diagnostic_grade_classifier.classify(str(len(clusters)), geom)
            measured_grade = verdict.grade.value if verdict.valid else None
            if measured_grade:
                accounted[measured_grade] += geom.area
            diagnostic_grade_trace.append({
                'planned': target_grade, 'target_area_mm2': target,
                'qualified_grade': measured_grade, 'reasons': verdict.reasons,
                'area_mm2': geom.area, 'processed_area_mm2': processed_area,
                'accounted_area_mm2': dict(accounted), 'seed_face': seed,
                'boundary_contact_mm': geom.boundary.intersection(boundary.boundary).length,
                'center_mm': list(geom.representative_point().coords)[0],
                'polygon_wkb': geom.wkb_hex,
            })''',
    ),
)


def install(module, minimum_effective_width, *, boundary_first=False, grade_classifier=None, planned_grades=False):
    source = inspect.getsource(module.generate_global_graph)
    changes = CHANGES
    if grade_classifier is not None:
        changes += AREA_CHANGES
        module.diagnostic_grade_trace = []
        module.diagnostic_grade_classifier = grade_classifier
    for old, new in changes:
        if source.count(old) != 1:
            raise ValueError('Finalization source must match the verified 0.8.6 candidate')
        source = source.replace(old, new)
    if planned_grades:
        mark = "    area_targets = {'P': cfg.area_ratio_p, 'M': cfg.area_ratio_m, 'S': cfg.area_ratio_s}\n"
        choice = '        target = _target_area(target_grade, cfg, rng)\n'
        if source.count(mark) != 1 or source.count(choice) != 1:
            raise ValueError('Planned grade ordering requires the audited area scheduler')
        source = source.replace(mark, mark + '    grade_queue = iter(plan_grade_queue(boundary.area, area_targets, cfg))\n')
        source = source.replace(choice, '        target_grade = next(grade_queue, target_grade)\n' + choice)
        module.plan_grade_queue = plan_grade_queue
    if boundary_first:
        old = 'key=lambda i: (faces[i].distance(boundary.boundary), rng.random()),'
        if source.count(old) != 1:
            raise ValueError('Seed ordering must match the verified 0.8.6 candidate')
        # Keep the same RNG calls. Prefer full faces touching a boundary edge,
        # followed by the existing interior distance ordering.
        source = source.replace(old, '''key=lambda i: boundary_seed_order(
            faces[i], boundary.boundary, rng.random()),''')
        module.boundary_seed_order = boundary_seed_order
    module.diagnostic_width_floor = minimum_effective_width
    exec(compile(source, '<isolated growth finalization diagnostic>', 'exec'), vars(module))


def boundary_seed_order(face, boundary, tie):
    distance = face.distance(boundary)
    if distance <= 1e-8 and face.boundary.intersection(boundary).length > 1e-6:
        return 1, face.area, tie
    return 0, distance, tie


def plan_grade_queue(boundary_area, targets, cfg):
    nominal_areas = {
        'P': sum(cfg.target_area_p_m2) * 500_000,
        'M': sum(cfg.target_area_m_m2) * 500_000,
        'S': sum(cfg.target_area_s_m2) * 500_000,
    }
    slots = []
    for grade, share in targets.items():
        count = round(boundary_area * share / nominal_areas[grade])
        slots.extend((index / count, -nominal_areas[grade], grade) for index in range(count))
    return [grade for _, _, grade in sorted(slots)]
