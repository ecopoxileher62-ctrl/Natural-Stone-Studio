"""Re-cut only the narrowest failed local part and one adjacent part."""
import argparse
import json
from pathlib import Path
from time import monotonic

import ezdxf
from shapely import from_wkb
from shapely.geometry import LineString, MultiPoint, Point
from shapely.ops import unary_union

from dxf_output_gate import _junction_degrees
from natural_stone_studio.core.grading import GradeClassifier
from probe_frozen_machining import EPS, cutting_options, measured
from shapely.ops import split


def decode(wkb):
    return from_wkb(bytes.fromhex(wkb))


def lines(geometry):
    if geometry.geom_type == 'LineString':
        return [geometry]
    return [part for component in getattr(geometry, 'geoms', ()) for part in lines(component)]


def run(probe, cad, output):
    output.mkdir(parents=True, exist_ok=False)
    data = json.loads(probe.read_bytes())
    style, = [row for row in data if row['style'] == 'A']
    sample, = [row for row in style['cases'] if row['selection'] == 'median-area']
    assert sample['parent'] == 'P05'
    parts = [decode(row['wkb']) for row in sample['pieces']]
    k, = [i for i,row in enumerate(sample['pieces']) if row['hard_failures']]
    parent = decode(sample['parent_outline_wkb'])
    failed = parts[k]
    original = [decode(row['wkb']) for row in sample['added_machining_seams']]
    stock = ezdxf.readfile(cad).modelspace()
    junctions = MultiPoint([Point(list(row.get_points('xy'))[index])
                            for row in stock.query('LWPOLYLINE[layer=="OF-填充"]') for index in (0,-1)])
    cutter = GradeClassifier()
    trial_count = 0
    started = monotonic()
    matched = None
    best = None
    neighbours = []
    for i, part in enumerate(parts):
        if i == k:
            continue
        shared = failed.boundary.intersection(part.boundary)
        if shared.length > EPS and failed.union(part).geom_type == 'Polygon':
            neighbours.append((shared.length, i, shared))
    for _, i, old_interface in sorted(neighbours, reverse=True)[:3]:
        joined = failed.union(parts[i])
        basis = measured(joined, cutter)
        untouched = [(j, part) for j, part in enumerate(parts) if j not in (k,i)]
        old_zone = old_interface.buffer(1e-6)
        old_atomic = lines(unary_union(original))
        keep = [segment for segment in old_atomic if segment.difference(old_zone).length > EPS]
        if unary_union(keep).intersection(old_interface).length > EPS:
            continue
        for cut in cutting_options(joined, basis['stock_fit']['best_rotation_degrees']):
            if trial_count >= 54 or monotonic()-started >= 14:
                break
            trial_count += 1
            new = list(split(joined, cut).geoms)
            if len(new) != 2 or any(child.area < 40000 or child.interiors for child in new):
                continue
            seam = new[0].boundary.intersection(new[1].boundary)
            if seam.geom_type != 'LineString' or seam.length <= EPS:
                continue
            if any(junctions.distance(Point(end)) < EPS for end in (seam.coords[0],seam.coords[-1])):
                continue
            measures = [measured(piece, cutter) for piece in new]
            errors = sum(len(row['hard_failures']) for row in measures)
            combined = unary_union([piece for _,piece in untouched] + new)
            discrepancy = combined.symmetric_difference(parent).area
            high_degree = sum(value >= 4 for value in
                              _junction_degrees(unary_union([parent.boundary,*keep,seam])).values())
            record = {'removed_pair':[k,i], 'removed_interface_wkb':old_interface.wkb_hex,
                      'new_seam_wkb':seam.wkb_hex, 'new_seam_length_mm':seam.length,
                      'new_pieces':[dict(wkb=piece.wkb_hex,**row) for piece,row in zip(new,measures)],
                      'unchanged_pieces':[j for j,_ in untouched], 'errors':errors, 'high_degree':high_degree,
                      'footprint_error_mm2':discrepancy}
            if best is None or (errors, high_degree, discrepancy) < (best['errors'],best['high_degree'],best['footprint_error_mm2']):
                best = record
            if errors == high_degree == 0 and discrepancy < EPS:
                matched = record
                break
        if matched:
            break
    result = {'parent':'P05', 'fixed_case_count':1, 'trials':trial_count,
              'elapsed_seconds':monotonic()-started, 'passed':matched is not None,
              'result':matched or best}
    (output/'A-P05-targeted-recut.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(result['trials'], result['passed'],
          [(part['effective_edges'],part['effective_width_mm'],part['hard_failures'])
           for part in (result['result'] or {}).get('new_pieces',[])])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('probe',type=Path)
    p.add_argument('cad',type=Path)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    run(args.probe,args.cad,args.output)
