"""Recover P35 width by transferring area across its final machining seam."""
import argparse
import json
from pathlib import Path
from time import monotonic

import ezdxf
from shapely.geometry import LineString, Point
from shapely.ops import polygonize, split
from resolve_p05 import EPS, GRADER, LAYER, decode, eligible, measured, noded
from dxf_output_gate import _junction_degrees


def repair(output):
    row = json.loads((output/'neighbour-attempts.json').read_bytes())['B']
    assert row['parent']=='P35' and not row['passed']
    parts = [decode(v['wkb']) for v in row['pieces']]
    parent = decode(row['parent_outline_wkb'])
    cuts = [decode(s['wkb']) for s in row['added_machining_seams']]
    strip, neighbour = parts[-2:]
    assert strip.boundary.intersection(neighbour.boundary).equals(cuts[-1])
    zone = strip.union(neighbour)
    width = measured(strip, GRADER)['effective_width_mm']
    x, y = cuts[-1].coords[0]
    u, v = cuts[-1].coords[-1]
    start = monotonic()
    log = []
    for reserve in (10, 5, 1, 15, 20, 25):
        if monotonic()-start >= 8:
            break
        # Triangle area transfer with the T endpoint held fixed.
        dy = 2*(200+reserve-width)*(strip.area/width)/(u-x)
        line = LineString([(2*x-u, 2*(y+dy)-v), (2*u-x, 2*v-y-dy)])
        pair = list(split(zone,line).geoms)
        if len(pair) != 2:
            continue
        seam = pair[0].boundary.intersection(pair[1].boundary)
        log.append(dict(target_reserve_mm=reserve, widths=[measured(p,GRADER)['effective_width_mm'] for p in pair]))
        if seam.geom_type!='LineString' or not eligible(pair):
            continue
        if seam.distance(Point(u,v)) > 1e-7:
            continue
        graph = noded(parent, cuts[:-1]+[seam])
        faces = list(polygonize(graph))
        if (len(faces)!=6 or not eligible(faces) or max(_junction_degrees(graph).values())>3
                or any(min(p.symmetric_difference(q).area for q in faces)>=EPS for p in parts[:-2])):
            continue
        record = dict(trials=log, replacement_pair=[dict(wkb=p.wkb_hex,**measured(p,GRADER)) for p in pair],
                      retained_indices=[0,1,2,3], retired=cuts[-1].wkb_hex,
                      machining_seams=[dict(wkb=s.wkb_hex,length_mm=s.length) for s in cuts[:-1]+[seam]])
        (output/'P35.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
        doc=ezdxf.new('R2018')
        doc.units=4
        doc.layers.new(LAYER,dxfattribs={'color':1})
        for c in cuts[:-1]+[seam]:
            doc.modelspace().add_lwpolyline(c.coords,dxfattribs={'layer':LAYER})
        doc.saveas(output/'B-P35-overlay.dxf')
        print(log)
        return
    raise RuntimeError(log)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    repair(parser.parse_args().output)
