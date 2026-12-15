"""Bounded local repair of the failed frozen P05 machining strip, in mm."""
import argparse
from itertools import combinations
import json
from math import hypot
from pathlib import Path
from time import monotonic

import ezdxf
from shapely import union_all
from shapely.geometry import LineString, Polygon
from shapely.ops import polygonize

from check_machining_overlay import decode
from dxf_output_gate import _junction_degrees
from natural_stone_studio.core.grading import GradeClassifier
from probe_frozen_machining import EPS, measured

ROOT = Path(__file__).resolve().parent
GRID = 1e-6
LAYER = 'NSS-加工分缝-试验'
GRADER = GradeClassifier()


def noded(parent, cuts):
    return union_all([parent.boundary, *cuts], grid_size=GRID)


def eligible(parts):
    return all(x.is_valid and not x.interiors and x.area >= 40000
               and not measured(x, GRADER)['hard_failures'] for x in parts)


def solve(sample):
    start = monotonic()
    parent = decode(sample['parent_outline_wkb'])
    original = [decode(item['wkb']) for item in sample['added_machining_seams']]
    parts = [decode(item['wkb']) for item in sample['pieces']]
    assert [i for i,p in enumerate(parts) if measured(p, GRADER)['hard_failures']] == [5]
    assert original[-1].equals(parts[4].boundary.intersection(parts[5].boundary))
    zone = parts[4].union(parts[5])
    # Fixed P05 outer arc, ordered from the end of the first retained cut.
    pts = list(zone.exterior.coords)[:-1]
    a = pts.index(original[0].coords[-1])
    pts = pts[a:] + pts[:a]
    if pts[1] == original[3].coords[-1]:
        pts = [pts[0]] + pts[:0:-1]
    assert pts[-1] == original[3].coords[-1]
    # Site spacing only selects possible ends. Every parent vertex is retained.
    sites = []
    for i, (x, y) in enumerate(pts):
        if not sites or hypot(x-pts[sites[-1]][0], y-pts[sites[-1]][1]) >= 23:
            sites.append(i)

    def controls():
        for i, j in combinations(sites, 2):
            x, y = pts[i]
            u, v = pts[j]
            # Two opposing rim segments in this specific CAD fixture (mm).
            if not (110 < y < 400 and 7190 < u < 7510 and v > 580):
                continue
            length = hypot(u-x, v-y)
            if length > zone.area/200 - 500:
                continue
            cap = Polygon(pts[i:j+1])
            if not cap.is_valid:
                continue
            for reserve in (10, 0, 20):
                target = (200+reserve)*length
                if not cap.area <= target <= zone.area-100000:
                    continue
                # Signed area gained by pulling the chord into the other side.
                height = 2*(target-cap.area)/length
                for f in (.5, .35, .65):
                    point = (x+(u-x)*f-(v-y)*height/length, y+(v-y)*f+(u-x)*height/length)
                    yield i, j, point

    trials = 0
    for i, j, control in controls():
        if trials >= 1800 or monotonic()-start >= 25:
            break
        trials += 1
        pair = [Polygon(pts[i:j+1]+[control]), Polygon(pts[j:]+pts[:i+1]+[control])]
        if not eligible(pair):
            continue
        if (pair[0].intersection(pair[1]).area >= EPS
                or union_all(pair).symmetric_difference(zone).area >= EPS):
            continue
        seam = LineString([pts[i], control, pts[j]])
        cuts = original[:-1]+[seam]
        graph = noded(parent, cuts)
        faces = list(polygonize(graph))
        if (len(faces) != 6 or not eligible(faces)
                or max(_junction_degrees(graph).values()) > 3
                or parent.symmetric_difference(union_all(faces)).area >= EPS
                or any(min(p.symmetric_difference(f).area for f in faces) >= EPS for p in parts[:4])):
            continue
        return cuts, dict(trials=trials, retired=original[-1].wkb_hex, retained_indices=[0,1,2,3],
                          replacement_pair=[dict(wkb=p.wkb_hex, **measured(p, GRADER)) for p in pair])
    raise RuntimeError(f'no passing P05 repair after {trials} trials')


def main(output):
    data = json.loads((ROOT/'machining-probe/machining-probe.json').read_bytes())
    sample, = [case for case in data[0]['cases'] if case['parent']=='P05']
    cuts, record = solve(sample)
    output.mkdir(parents=True, exist_ok=False)
    doc = ezdxf.new('R2018')
    doc.units = 4
    doc.layers.new(LAYER, dxfattribs={'color': 1})
    for line in cuts:
        doc.modelspace().add_lwpolyline(line.coords, dxfattribs={'layer': LAYER})
    doc.saveas(output/'A-P05-overlay.dxf')
    record['machining_seams'] = [dict(wkb=line.wkb_hex, length_mm=line.length) for line in cuts]
    (output/'P05.json').write_text(json.dumps(record, indent=2)+'\n', encoding='utf-8')
    print('P05', record['trials'], 'trials', sum(line.length for line in cuts), 'mm')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    main(parser.parse_args().output)
