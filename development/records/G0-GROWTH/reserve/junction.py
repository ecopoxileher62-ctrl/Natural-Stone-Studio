"""Reserve one medium board at the real B G004/G011/G009 junction."""

from dataclasses import asdict
from math import hypot
from pathlib import Path
import sys

from shapely import from_wkb
from shapely.geometry import Point, Polygon
from shapely.ops import nearest_points

from allocate import area_deviation, area_shares, match_full, reserve_once
from followup import grade_info, load, write


def reserve_shape(junction, toward, shift, donor):
    x, y = junction.coords[0]
    dx, dy = toward.x-x, toward.y-y
    distance = hypot(dx, dy)
    ux, uy = dx/distance, dy/distance

    def footprint(depth):
        vertices = [(-70,-112), (-70,112), (depth*.43,162), (depth*.89,129),
                    (depth,20), (depth*.92,-119), (depth*.46,-161)]
        return Polygon([(x+a*ux-(b+shift)*uy, y+a*uy+(b+shift)*ux) for a,b in vertices])

    low, high = 250.0, 800.0
    for _ in range(14):
        mid = (low+high)/2
        if donor.intersection(footprint(mid)).area < 180_000.0:
            low = mid
        else:
            high = mid
    return footprint((low+high)/2)


def reserve_medium(out):
    from natural_stone_studio.core.engine import EngineInput, PavingEngine
    from natural_stone_studio.core.grading import GradeClassifier
    from natural_stone_studio.core.semantic_geometry import semantic_corners
    from natural_stone_studio.core.topology import build_shared_seam_topology, validate_closed_regions
    from natural_stone_studio.reference_paving import write_preview
    from replay import check_full

    old = load(out / 'B-edge-geometry.json')
    boundary = from_wkb(bytes.fromhex(old['boundary_wkb']))
    stones = {key: from_wkb(bytes.fromhex(raw)) for key,raw in old['stones'].items()}
    classifier = GradeClassifier()
    protected = {}
    for key, polygon in stones.items():
        grade = classifier.classify(key, polygon)
        if grade.valid and grade.grade.value == 'S':
            protected[key] = polygon.wkb_hex
    left, right, pinned = (stones[key] for key in ('G004', 'G011', 'G009'))
    pair = left.union(right)
    assert pair.geom_type == 'Polygon' and pair.is_valid and not pair.interiors
    rim_point, seam_point = nearest_points(pinned.boundary, left.boundary.intersection(right.boundary))
    if rim_point.distance(seam_point) > 1e-5:
        raise ValueError('No original G004/G011/G009 junction found')
    check_args = ((PavingEngine, EngineInput), build_shared_seam_topology, validate_closed_regions)
    _, baseline = check_full(boundary, stones, *check_args)
    attempts, viable = [], []
    for index, toward in enumerate((pair.representative_point(), left.centroid, right.centroid)):
        for shift in (-55.0, 55.0):
            footprint = reserve_shape(rim_point, toward, shift, pair)
            reserved = pair.intersection(footprint)
            pieces = {'G004': left.difference(reserved), 'G011': right.difference(reserved), 'JUNCTION-M': reserved}
            row = {'axis': index, 'shift_mm': shift, 'footprint_mm': list(footprint.exterior.coords),
                   'piece_grades': [grade_info(classifier, key, polygon) for key,polygon in pieces.items()]}
            attempts.append(row)
            grades = row['piece_grades']
            if (not all(grade['valid_polygon'] and not grade['reasons'] for grade in grades)
                    or [grade['grade'] for grade in grades] != ['M','P','M']):
                row['status'] = 'does_not_preserve_qualified_medium_and_large_with_new_medium'
                continue
            contacts = [float(piece.boundary.intersection(pinned.boundary).length) for piece in pieces.values()]
            row['contact_with_pinned_g009_mm'] = contacts
            if min(contacts) <= 20.0:
                row['status'] = 'does_not_add_third_medium_or_large_neighbor'
                continue
            candidate = {**stones, **pieces}
            shares = area_shares(candidate, classifier, boundary.area)
            row.update(status='eligible', shares=shares)
            viable.append((area_deviation(shares), index, shift, row, candidate))
    chosen = None
    for _, _, _, attempt, candidate in sorted(viable, key=lambda item:item[:3])[:4]:
        passed, topology, quality = match_full(boundary, candidate, protected, baseline, check_args)
        attempt['quality'] = quality
        if not passed or quality['small_cluster_violations']:
            attempt['status'] = 'full_check_refused'
            continue
        shares = area_shares(candidate, classifier, boundary.area)
        attempt['status'] = 'selected_geometry'
        extra = []
        if (area_deviation(shares) > 1e-10 and shares.get('M',0) > .55
                and .30 <= shares.get('P',0) <= .40 and .10 <= shares.get('S',0) < .20):
            budget = min((.20-shares['S'])*boundary.area, max(112_000.0,(shares['M']-.55)*boundary.area))
            result, next_topology, next_quality, extra = reserve_once(
                boundary,candidate,protected,quality,classifier,check_args,budget,semantic_corners,4,edge_width=335.0,
            )
            if next_topology is not None:
                candidate, topology, quality = result, next_topology, next_quality
                shares = area_shares(candidate, classifier, boundary.area)
        chosen = {'attempt': attempt, 'quality': quality, 'shares': shares,
                  'area_mix_passed': area_deviation(shares) <= 1e-10, 'extra_small_trials': extra,
                  'protected_small_ids': sorted(protected)}
        write(out / 'B-junction-geometry.json', {'boundary_wkb': boundary.wkb_hex,
                                              'stones': {key: p.wkb_hex for key,p in candidate.items()},
                                              'topology': asdict(topology)})
        write_preview(boundary, topology, out / 'B-junction-diagnostic.svg')
        break
    write(out / 'B-junction.json', {'attempts': attempts, 'chosen': chosen, 'baseline': baseline})
    print('B junction medium reservation:', len(attempts), 'chosen:', bool(chosen))


if __name__ == '__main__':
    sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
    reserve_medium(Path(__file__).resolve().parent)
