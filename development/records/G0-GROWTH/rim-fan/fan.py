"""Generate a three-medium reservation around G009 without editing any small board."""

from collections import Counter
from dataclasses import asdict
from hashlib import sha256
import json
from math import cos, hypot, radians, sin
from pathlib import Path
import sys

from shapely import from_wkb
from shapely.geometry import LineString, Point
from shapely.ops import linemerge, polygonize, unary_union

HERE = Path(__file__).resolve().parent
RESERVE = HERE.parent / 'reserve'
sys.path.insert(0, str(RESERVE))
from allocate import AREA_TOLERANCE, area_deviation, area_shares, check_full


BOARD_IDS = ('G002', 'G004', 'G005')


def read_geometry(path):
    raw = path.read_bytes().replace(b'\r\n', b'\n')
    data = json.loads(raw)
    boundary = from_wkb(bytes.fromhex(data['boundary_wkb']))
    stones = {key: from_wkb(bytes.fromhex(value)) for key, value in data['stones'].items()}
    return sha256(raw).hexdigest(), boundary, stones


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=lambda geom: geom.wkb_hex) + '\n',
                    encoding='utf-8', newline='\n')


def exit_on_region(region, joint, direction_deg):
    angle = radians(direction_deg)
    ray = LineString([joint, (joint[0] + 5000*sin(angle), joint[1] + 5000*cos(angle))])
    clipped = ray.intersection(region)
    parts = [g for g in getattr(clipped, 'geoms', (clipped,))
             if g.geom_type == 'LineString' and not g.is_empty and g.distance(Point(joint)) <= 1e-7]
    if not parts:
        return None
    segment = max(parts, key=lambda g: g.length)
    return max((segment.coords[0], segment.coords[-1]), key=lambda p: hypot(p[0]-joint[0], p[1]-joint[1]))


def blade(joint, end, bend):
    dx, dy = end[0]-joint[0], end[1]-joint[1]
    length = hypot(dx, dy)
    ux, uy = dx/length, dy/length
    mid = (joint[0]+dx*.47-bend*uy, joint[1]+dy*.47+bend*ux)
    tail_dx, tail_dy = end[0]-mid[0], end[1]-mid[1]
    tail_length = hypot(tail_dx, tail_dy)
    tail = (end[0]+12*tail_dx/tail_length, end[1]+12*tail_dy/tail_length)
    return LineString([joint, mid, end, tail])


def partition(region, curves):
    network = unary_union([region.boundary, *curves])
    cells = [polygon for polygon in polygonize(network)
             if polygon.area > AREA_TOLERANCE and region.covers(polygon.representative_point())]
    if len(cells) != 3 or any(not cell.is_valid or cell.interiors for cell in cells):
        return None
    joined = unary_union(cells)
    if (joined.symmetric_difference(region).area > AREA_TOLERANCE or
            sum(cell.area for cell in cells)-joined.area > AREA_TOLERANCE):
        return None
    return cells


def assign(cells, stones):
    # Three named pieces: retain the IDs against the highest total original overlap.
    from itertools import permutations

    return dict(zip(BOARD_IDS, max(permutations(cells), key=lambda order: sum(
        cell.intersection(stones[key]).area for key, cell in zip(BOARD_IDS, order)
    ))))


def connected_three_way(region, pinned, stones, classifier):
    contact = region.boundary.intersection(pinned.boundary)
    if contact.geom_type != 'LineString':
        contact = linemerge(contact)
    if contact.geom_type != 'LineString' or contact.length < 100.0:
        raise ValueError('Expected a single reserved shared span for G009')
    fixed = contact.interpolate(.50, normalized=True).coords[0]
    baseline_x = (fixed[0] + region.centroid.x)/2
    run_up = region.bounds[3] - fixed[1]
    attempts, candidates = [], []
    for level in (.46, .56, .66):
        joint = (baseline_x, fixed[1]+level*run_up)
        for angles in ((-35, 50), (-52, 68)):
            first, second = (exit_on_region(region, joint, angle) for angle in angles)
            for bends in ((0,0,0), (35,-50,50), (-35,50,-50)):
                row = {'joint_mm': joint, 'side_degrees': angles, 'seam_bends_mm': bends}
                attempts.append(row)
                if not region.contains(Point(joint)) or first is None or second is None:
                    row['status'] = 'no_valid_joint_or_exits'
                    continue
                curves = [blade(joint, end, bend) for end,bend in zip((fixed, first, second), bends)]
                row['cut_lines_mm'] = [list(curve.coords) for curve in curves]
                cells = partition(region, curves)
                if cells is None:
                    row['status'] = 'not_three_connected_regions'
                    continue
                shares_contact = [cell.boundary.intersection(pinned.boundary).length for cell in cells]
                row['g009_shared_mm'] = shares_contact
                if sum(overlap > 25.0 for overlap in shares_contact) != 2:
                    row['status'] = 'missing_two_meaningful_medium_contacts'
                    continue
                replacements = assign(cells, stones)
                grades = [classifier.classify(key, shape) for key,shape in replacements.items()]
                row['grades'] = [asdict(grade) for grade in grades]
                if any(not grade.valid or grade.grade.value != 'M' for grade in grades):
                    row['status'] = 'not_three_qualified_medium_stones'
                    continue
                row['status'] = 'eligible'
                candidates.append((max(grade.measure.aspect_ratio for grade in grades), row, replacements))
    return attempts, sorted(candidates, key=lambda item:item[0])


def run():
    from natural_stone_studio.core.engine import EngineInput, PavingEngine
    from natural_stone_studio.core.grading import GradeClassifier
    from natural_stone_studio.core.topology import build_shared_seam_topology, validate_closed_regions
    from natural_stone_studio.reference_paving import write_preview

    full_args = ((PavingEngine, EngineInput), build_shared_seam_topology, validate_closed_regions)
    classifier = GradeClassifier()
    a_path = RESERVE / 'A-edge-wide-geometry.json'
    a_hash, a_boundary, a_stones = read_geometry(a_path)
    _, a_check = check_full(a_boundary, a_stones, *full_args)
    a_area = area_shares(a_stones, classifier, a_boundary.area)
    assert a_check['engine_accepted'] and not a_check['small_cluster_violations'] and area_deviation(a_area) < 1e-10
    b_hash, boundary, stones = read_geometry(RESERVE / 'B-edge-geometry.json')
    _, b_check = check_full(boundary, stones, *full_args)
    b_area = area_shares(stones, classifier, boundary.area)
    fixed = {key: stone.wkb_hex for key,stone in stones.items() if classifier.classify(key,stone).grade.value == 'S'}
    region = unary_union([stones[key] for key in BOARD_IDS])
    assert region.geom_type == 'Polygon' and region.is_valid and not region.interiors
    attempts, eligible = connected_three_way(region, stones['G009'], stones, classifier)
    chosen = None
    for _, row, replacements in eligible[:4]:
        proposal = {**stones, **replacements}
        assert all(proposal[key].wkb_hex == value for key,value in fixed.items())
        topology, quality = check_full(boundary, proposal, *full_args)
        shares = area_shares(proposal, classifier, boundary.area)
        row.update(full_review=quality, area_shares=shares)
        if (quality['engine_accepted'] and not quality['four_way_nodes_mm'] and not quality['closed_errors']
                and not quality['small_cluster_violations'] and area_deviation(shares) < 1e-10):
            row['status'] = 'selected'
            chosen = row
            write(HERE / 'B-fan-geometry.json', {'boundary_wkb': boundary.wkb_hex,
                                               'stones': {key:p.wkb_hex for key,p in proposal.items()},
                                               'topology': asdict(topology)})
            write_preview(boundary, topology, HERE / 'B-fan-diagnostic.svg')
            break
        row['status'] = 'full_check_refused'
    assert read_geometry(a_path)[0] == a_hash
    counts = dict(Counter(row['status'] for row in attempts))
    write(HERE / 'fan.json', {'a': {'sha256': a_hash, 'quality': a_check, 'area_shares': a_area},
                            'b': {'sha256': b_hash, 'baseline_quality': b_check, 'baseline_areas': b_area,
                                  'pinned_small_ids': sorted(fixed), 'zone_ids': BOARD_IDS,
                                  'zone_area_mm2': region.area, 'counts': counts, 'selected': chosen,
                                  'attempts': attempts}})
    print('B fan', counts, 'local pass:', bool(chosen))


if __name__ == '__main__':
    sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
    run()
