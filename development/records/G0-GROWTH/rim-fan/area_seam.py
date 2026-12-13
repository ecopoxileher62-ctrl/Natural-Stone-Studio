"""Reserve the two B medium neighbors with an area-constrained seam."""

from collections import Counter
from dataclasses import asdict
from math import hypot
import sys

from shapely.geometry import LineString, Polygon
from shapely.ops import linemerge, split, unary_union

from fan import AREA_TOLERANCE, HERE, RESERVE, area_deviation, area_shares, check_full, read_geometry, write


def seam_for_area(region, entrance, fraction, bend):
    x, y = entrance
    left, _, right, top = region.bounds
    end_y = top + 80.0
    height = end_y - y

    def route(end_x):
        dx = end_x - x
        upper = [(x, y), (x+.36*dx+bend, y+.36*height),
                 (x+.69*dx-bend, y+.69*height), (end_x, end_y)]
        lower = (x-(upper[1][0]-x)*30/(.36*height), y-30.0)
        return [lower, *upper]

    low, high = left - 2000.0, right + 2000.0
    for _ in range(18):
        end_x = (low + high) / 2
        nodes = route(end_x)
        mask = Polygon([(low-3000.0, nodes[0][1]), *nodes, (low-3000.0, end_y)])
        if region.intersection(mask).area < region.area*fraction:
            low = end_x
        else:
            high = end_x
    return LineString(route((low+high)/2))


def side_routes(region, contact):
    anchor = contact.interpolate(.50, normalized=True).coords[0]
    xmin, _, xmax, ymax = region.bounds
    for level in (.48, .63):
        y = anchor[1]+level*(ymax-anchor[1])
        sliced = region.intersection(LineString([(xmin-10,y),(xmax+10,y)]))
        intervals = [line for line in getattr(sliced,'geoms',(sliced,)) if line.geom_type == 'LineString']
        ends = [point for line in intervals for point in (line.coords[0],line.coords[-1])]
        if not ends:
            continue
        for side,end in (('west',min(ends)),('east',max(ends))):
            dx, dy = end[0]-anchor[0],end[1]-anchor[1]
            length = hypot(dx,dy)
            if length < 1e-6:
                continue
            nx, ny = -dy/length, dx/length
            sign = -1 if side == 'west' else 1
            for size in (110.0, 220.0, 330.0):
                offset = sign*size
                mid1 = (anchor[0]+dx*.33+nx*offset,anchor[1]+dy*.33+ny*offset)
                mid2 = (anchor[0]+dx*.67+nx*offset,anchor[1]+dy*.67+ny*offset)
                ledge = hypot(mid1[0]-anchor[0], mid1[1]-anchor[1])
                tail = hypot(end[0]-mid2[0],end[1]-mid2[1])
                start = (anchor[0]+18*(anchor[0]-mid1[0])/ledge,anchor[1]+18*(anchor[1]-mid1[1])/ledge)
                finish = (end[0]+18*(end[0]-mid2[0])/tail,end[1]+18*(end[1]-mid2[1])/tail)
                yield {'side':side,'level_fraction':level,'bend_mm':size}, LineString([start,anchor,mid1,mid2,end,finish])


def routes(region, contact):
    for anchor in (.30,.50,.70):
        entrance = contact.interpolate(anchor,normalized=True).coords[0]
        for fraction in (.52,.60):
            for bend in (-90.0,90.0):
                yield {'anchor_fraction':anchor,'area_fraction':fraction,'bend_mm':bend}, seam_for_area(
                    region,entrance,fraction,bend)


def run(*, side=False):
    from natural_stone_studio.core.engine import EngineInput, PavingEngine
    from natural_stone_studio.core.grading import GradeClassifier
    from natural_stone_studio.core.topology import build_shared_seam_topology, validate_closed_regions
    from natural_stone_studio.reference_paving import write_preview

    classifier = GradeClassifier()
    full_args = ((PavingEngine, EngineInput), build_shared_seam_topology, validate_closed_regions)
    path = RESERVE / 'B-edge-geometry.json'
    digest, boundary, stones = read_geometry(path)
    selected_ids = ('G004', 'G005')
    region = unary_union([stones[key] for key in selected_ids])
    assert region.geom_type == 'Polygon' and region.is_valid and not region.interiors
    contact = region.boundary.intersection(stones['G009'].boundary)
    if contact.geom_type != 'LineString':
        contact = linemerge(contact)
    assert contact.geom_type == 'LineString'
    _, before = check_full(boundary, stones, *full_args)
    protected = {key: stone.wkb_hex for key,stone in stones.items() if classifier.classify(key,stone).grade.value == 'S'}
    attempts, viable = [], []
    for row,curve in (side_routes(region,contact) if side else routes(region,contact)):
        row['cut_mm'] = list(curve.coords)
        attempts.append(row)
        cells = list(split(region, curve).geoms)
        if (len(cells) != 2 or any(not p.is_valid or p.interiors for p in cells)
                or unary_union(cells).symmetric_difference(region).area > AREA_TOLERANCE):
            row['status'] = 'not_two_connected_regions'
            continue
        cells.sort(key=lambda polygon: -polygon.intersection(stones['G004']).area)
        grades = [classifier.classify(key, polygon) for key,polygon in zip(selected_ids,cells)]
        row['grades'] = [asdict(grade) for grade in grades]
        row['g009_shared_mm'] = [polygon.boundary.intersection(stones['G009'].boundary).length for polygon in cells]
        if min(row['g009_shared_mm']) <= 25.0:
            row['status'] = 'not_two_meaningful_contacts'
        elif any(not grade.valid or grade.grade.value != 'M' for grade in grades):
            row['status'] = 'not_two_qualified_medium_stones'
        else:
            row['status'] = 'eligible'
            viable.append((max(g.measure.aspect_ratio for g in grades), row, {**stones, **dict(zip(selected_ids,cells))}))
    accepted = None
    label = 'side-seam' if side else 'area-seam'
    for _, row, candidate in sorted(viable, key=lambda value: value[0])[:4]:
        assert all(candidate[key].wkb_hex == value for key,value in protected.items())
        topology, quality = check_full(boundary, candidate, *full_args)
        shares = area_shares(candidate, classifier, boundary.area)
        row.update(full_review=quality, area_shares=shares)
        if (not quality['engine_accepted'] or quality['closed_errors'] or quality['four_way_nodes_mm']
                or quality['small_cluster_violations'] or area_deviation(shares) > 1e-10):
            row['status'] = 'full_check_refused'
            continue
        row['status'] = 'selected'
        accepted = row
        write(HERE / f'B-{label}-geometry.json', {'boundary_wkb': boundary.wkb_hex,
                                                 'stones': {key:p.wkb_hex for key,p in candidate.items()},
                                                 'topology': asdict(topology)})
        write_preview(boundary, topology, HERE / f'B-{label}-diagnostic.svg')
        break
    counts = dict(Counter(row['status'] for row in attempts))
    write(HERE / f'{label}.json', {'source_sha256': digest, 'protected_small_ids': sorted(protected),
                                  'before': before, 'attempts': attempts, 'selected': accepted, 'counts': counts})
    print('B', label, counts, 'local pass:', bool(accepted))


if __name__ == '__main__':
    sys.path.insert(0, sys.argv[1])
    run(side='--side' in sys.argv[2:])
