"""Exercise local A occupancy repair and exact B boundary reservations."""

from dataclasses import asdict
from hashlib import sha256
import json
import sys
from time import monotonic

from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from construct_seam import AREA_EPS, DOMAIN, HERE, LENGTH_EPS, components, decode, evaluate_cut
from admission import area_constraints, eligibility
from audit import BASE, FIXTURE, PINS, read_git
from cyclic_probe import isolated_counter


def repair_a(classify, minimum_piece_area):
    trace = json.loads((HERE / 'A.json').read_bytes())['trace']
    direct = json.loads((HERE / 'construct-seam.json').read_bytes())['A']
    proposed, *_ = [row for row in direct['attempts'] if row['failures'] == ['REMAINDER_BELOW_MINIMUM_STONE_AREA']]
    small, medium = [decode(row['piece_wkb']) for row in trace[:2]]
    free = DOMAIN.difference(small.union(medium))
    pocket, = [part for part in components(free) if part.area < minimum_piece_area]
    choices = []
    for key, shape in (('S', small), ('M', medium)):
        if shape.boundary.intersection(pocket.boundary).length <= LENGTH_EPS:
            continue
        replacement = shape.union(pocket)
        if replacement.geom_type == 'Polygon' and replacement.is_valid and not replacement.interiors:
            grade, reasons = eligibility(key, replacement, classify)
            if grade == key and not reasons:
                choices.append((key, replacement))
    if len(choices) != 1:
        raise ValueError('Expected a unique admissible neighbouring owner of the A pocket')
    owner, replacement = choices[0]
    reserved = {'S': small, 'M': medium, owner: replacement}
    assert reserved['S'].intersection(reserved['M']).area <= AREA_EPS
    outcome = evaluate_cut(DOMAIN.difference(unary_union(list(reserved.values()))), decode(proposed['cut']),
                           classify, {'P': 0, **{k: g.area for k, g in reserved.items()}}, minimum_piece_area)
    return {**outcome, 'pocket_mm2': pocket.area, 'pocket': pocket.wkb_hex,
            'owner': owner, 'owner_measure': asdict(classify(owner, replacement).measure),
            'frozen_wkb': {key: shape.wkb_hex for key, shape in reserved.items()}}


def bow(start, end, ratio):
    """One quadratic arc, displaced to the left of the oriented chord."""
    dx, dy = end[0] - start[0], end[1] - start[1]
    return [(start[0] + t * dx - 4 * t * (1 - t) * dy * ratio,
             start[1] + t * dy + 4 * t * (1 - t) * dx * ratio)
            for t in (step / 24 for step in range(25))]


def pinned_large(domain, archived, seams, *, rim_expansion):
    key = 'G011'
    fixed = []
    for pin in ('G008', 'G009', 'G012'):
        line, = [line for pair, line in seams if pair == {pin, key}]
        fixed.append(list(line.coords))
    a, b, c = fixed
    assert b[-1] == c[0]
    rim, = [line for pair, line in seams if pair == {key}]
    left, right = sorted((rim.coords[0], rim.coords[-1]))
    assert domain.boundary.covers(LineString([left, right]))

    if rim_expansion:
        def rim_curve(start, end, inward):
            return [(start[0] + t * (end[0] - start[0]) + 4 * t * (1 - t) * inward,
                     start[1] + t * (end[1] - start[1]))
                    for t in (step / 24 for step in range(25))]

        def build_rim(extension):
            start = (left[0] - extension, left[1])
            end = (right[0] + extension, right[1])
            return Polygon(rim_curve(start, a[0], 25)[:-1] + a + b + c[1:]
                           + rim_curve(c[-1], end, -25)[1:])

        base_area = build_rim(0).area
        gain_per_mm = (build_rim(100).area - base_area) / 100
        extension = (archived[key].area - base_area) / gain_per_mm
        return build_rim(extension), {'rim_extension_per_end_mm': extension}, extension >= 0

    def build(top_bow):
        return Polygon(bow(left, a[0], .045)[:-1] + a + bow(a[-1], b[0], top_bow)[1:-1]
                       + b + c[1:] + bow(c[-1], right, .045)[1:])

    base_area = build(0).area
    gain_per_unit_bow = (build(.25).area - base_area) / .25
    top_bow = (archived[key].area - base_area) / gain_per_unit_bow
    return build(top_bow), {'top_bow_fraction_of_chord': top_bow}, 0 <= top_bow <= .55


def corner_locations(geometry, seams, semantic):
    counter = isolated_counter(semantic)
    locations = []
    for coords, angle, _, _ in counter['semantic_corners'](geometry):
        point = Point(coords)
        owners = [sorted(pair - {'G011'})[0] for pair, line in seams
                  if 'G011' in pair and len(pair) == 2 and (pair & set(PINS))
                  and line.distance(point) <= LENGTH_EPS
                  and all(point.distance(Point(endpoint)) > LENGTH_EPS
                          for endpoint in (line.coords[0], line.coords[-1]))]
        locations.append({'point_mm': coords, 'accumulated_degrees': angle, 'locked_seam': owners})
    return locations


def check_b(classify, minimum_piece_area, semantic, *, rim_expansion=False, builder=None):
    sample = read_git(BASE, FIXTURE)
    domain = decode(sample['boundary_wkb'])
    manifest = json.loads((HERE.parent / 'pin-lock.json').read_bytes())
    archived = {key: decode(value) for key, value in sample['stones'].items()}
    # These original shape objects are inserted before any new geometry is built.
    layout = {key: archived[key] for key in PINS}
    digests = {key: sha256(g.wkb).hexdigest() for key, g in layout.items()}
    assert digests == manifest['wkb_sha256']
    seams = [({use['stone_id'] for use in row['uses']}, decode(row['geometry']))
             for row in sample['topology']['seams'].values()]
    if builder is None:
        replacement, parameters, eligible_geometry = pinned_large(domain, archived, seams, rim_expansion=rim_expansion)
    else:
        replacement, parameters, eligible_geometry = builder(domain, archived, seams)
    result = {**parameters, 'geometry': replacement.wkb_hex, 'B_wkb_sha256': digests}
    if not replacement.is_valid or not eligible_geometry or replacement.difference(domain).area > AREA_EPS:
        return {**result, 'failures': ['INVALID_OR_EXCESSIVE_FREE_ARC']}

    # Reserve each original neighbour by its geometry and test its full pinned
    # interface after the new candidate is carved out. Regions away from pins
    # are provisional, so record any residual regions for the next front.
    other = {key: shape.difference(replacement) for key, shape in archived.items()
             if key not in PINS and key != 'G011'}
    layout.update(other, G011=replacement)
    failures = []
    pin_overlap = sum(replacement.intersection(archived[pin]).area for pin in PINS)
    if pin_overlap > AREA_EPS:
        failures.append('CUT_OVERLAPS_LOCKED_STONE')
    loss = {}
    archive_loss = {}
    allowed = {}
    for pin in PINS:
        for pair, line in seams:
            if pin not in pair or len(pair) != 2:
                continue
            owner, = pair - {pin}
            allowed.setdefault((pin, owner), []).append(line)
            for key in pair:
                before = line.difference(archived[key].boundary.buffer(LENGTH_EPS))
                after = line.difference(layout[key].boundary.buffer(LENGTH_EPS))
                if before.length > 10 * LENGTH_EPS:
                    archive_loss[f'{pin}:{owner}:{key}'] = max(before.length, archive_loss.get(f'{pin}:{owner}:{key}', 0))
                new_uncovered = after.difference(before.buffer(LENGTH_EPS)).length
                if new_uncovered > 10 * LENGTH_EPS:
                    loss[f'{pin}:{owner}:{key}'] = max(new_uncovered, loss.get(f'{pin}:{owner}:{key}', 0))
    extra = {}
    for pin in PINS:
        for owner, region in layout.items():
            if owner == pin:
                continue
            interface = layout[pin].boundary.intersection(region.boundary.buffer(LENGTH_EPS))
            known = unary_union(allowed.get((pin, owner), [])).buffer(100 * LENGTH_EPS)
            previous = archived[pin].boundary.intersection(archived[owner].boundary.buffer(LENGTH_EPS))
            novel = interface.difference(known.union(previous.buffer(LENGTH_EPS))).length
            if novel > 200 * LENGTH_EPS:
                extra[f'{pin}:{owner}'] = novel
    if loss or extra:
        failures.append('LOCKED_NEIGHBOUR_CHANGED')
    if archive_loss:
        failures.append('ARCHIVED_NEIGHBOUR_LINE_MISMATCH')
    sizes = {pin: asdict(classify(pin, layout[pin]).measure) for pin in PINS}
    if any(row['effective_edge_count'] > 8 for row in sizes.values()):
        failures.append('LOCKED_STONE_EDGE_LIMIT')
    qualified, rejected = eligibility('G011', replacement, classify)
    failures.extend(rejected)
    if qualified != 'P':
        failures.append('NOT_P')
    if qualified == 'P' and pin_overlap <= AREA_EPS:
        s_area = sum(layout[pin].area for pin in PINS)
        p_area = replacement.area
        remaining = domain.difference(unary_union([replacement, *(layout[pin] for pin in PINS)]))
        budget = area_constraints({'P': p_area, 'M': 0, 'S': s_area}, remaining.area, domain.area)
        failures.extend(budget['failures'])
        result.update(remaining_budget_if_pins_credit_s=budget,
                      free_components_mm2=sorted(part.area for part in components(remaining)))
        if any(part.area < minimum_piece_area for part in components(remaining)):
            failures.append('REMAINDER_BELOW_MINIMUM_STONE_AREA')
    assert {pin: sha256(layout[pin].wkb).hexdigest() for pin in PINS} == digests
    leftover = domain.difference(unary_union(list(layout.values())))
    neighbours = {pin: sorted(owner for child, owner in allowed if child == pin) for pin in PINS}
    def small_neighbours(geometries, owners):
        return [key for key in owners if geometries[key].geom_type == 'Polygon'
                and (verdict := classify(key, geometries[key])).valid
                and verdict.grade is not None and verdict.grade.value == 'S']

    return {**result, 'P_measure': asdict(classify('G011', replacement).measure),
            'P_grade': qualified, 'pin_measure': sizes, 'pin_overlap_mm2': pin_overlap,
            'locked_neighbours': neighbours, 'archive_contact_mismatch_mm': archive_loss,
            'small_neighbours_by_stock_grade': {
                pin: {'archived': small_neighbours(archived, owners), 'provisional': small_neighbours(layout, owners)}
                for pin, owners in neighbours.items()},
            'lost_contact_mm': loss, 'unplanned_contact_mm': extra, 'provisional_uncovered_mm2': leftover.area,
            'provisional_disconnected_owners': sorted(key for key, shape in other.items()
                                                       if len(components(shape)) != 1),
            'archive_P_turns': corner_locations(archived['G011'], seams, semantic),
            'provisional_P_turns': corner_locations(replacement, seams, semantic),
            'layout': {key: shape.wkb_hex for key, shape in layout.items()}, 'failures': failures}


def main():
    sys.path.insert(0, sys.argv[1])
    from natural_stone_studio.core import semantic_geometry
    from natural_stone_studio.core.grading import GradeClassifier

    grader = GradeClassifier()
    minimum_piece_area = min(band.min_length_mm * band.min_effective_width_mm for band in grader.config.bands)
    start = monotonic()
    if '--rim' in sys.argv[2:]:
        results = {'B': check_b(grader.classify, minimum_piece_area, semantic_geometry, rim_expansion=True)}
        path = HERE / 'place-pins-rim.json'
    else:
        results = {'A': repair_a(grader.classify, minimum_piece_area),
                   'B': check_b(grader.classify, minimum_piece_area, semantic_geometry)}
        path = HERE / 'place-pins.json'
    path.write_text(json.dumps(results, indent=2) + '\n', encoding='utf-8', newline='\n')
    for style, row in results.items():
        print(style, row['failures'], (row.get('measure') or row.get('P_measure') or {}).get('effective_edge_count'))
    print(f'elapsed_s={monotonic() - start:.3f}')


if __name__ == '__main__':
    main()
