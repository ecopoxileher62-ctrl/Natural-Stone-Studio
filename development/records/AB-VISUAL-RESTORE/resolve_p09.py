"""Reallocate the two P09 arcs whose measured corner count depends on ring start."""
import argparse
import json
from pathlib import Path
from time import monotonic

import ezdxf
from shapely import union_all
from shapely.geometry import LineString, Polygon
from shapely.ops import polygonize
from check_neighbours import load_cases, SOURCE
from dxf_output_gate import _entity_lines
from probe_frozen_machining import DOMAIN
from resolve_p05 import GRID, GRADER, LAYER, eligible, measured, noded


def repair(output):
    parents, cases, _ = load_cases('A',output,initial=True)
    cuts, parts = cases['P09']
    drawing = ezdxf.readfile(SOURCE/'A-numbered-diagnostic.dxf')
    base = [LineString(_entity_lines(e)) for e in drawing.modelspace().query('LWPOLYLINE[layer=="OF-填充"]')]
    common = [DOMAIN.boundary,*base,*cases['P05'][0],*cases['M26'][0]]
    def read(lines, full):
        graph = (union_all([*common,*lines], grid_size=GRID) if full
                 else noded(parents['P09'],lines))
        faces = list(polygonize(graph))
        return [next(f for f in faces if f.contains(p.representative_point())) for p in parts]

    local, full = read(cuts, False)[1], read(cuts, True)[1]
    assert local.equals(full)
    evidence = dict(local=local.wkb_hex, full=full.wkb_hex,
                    edges=[measured(p,GRADER)['effective_edges'] for p in [local,full]])
    vertices = sorted((x,y) for x,y in parents['P09'].exterior.coords if 6091<x<6280 and y>1480)
    start = monotonic()
    log = []
    flank = sorted([(x,y) for x,y in parents['P09'].exterior.coords
                    if x<5600 and 1110<y<1260],key=lambda p:abs(p[1]-1196))
    pairs = [(vertices[i],q) for q in flank[::3] for i in (8,15,4)]
    for point,q in pairs[:24]:
        if monotonic()-start>=12:
            break
        seam = LineString([cuts[0].coords[0],cuts[1].coords[-1],point])
        trial = [seam,LineString([q,cuts[1].coords[-1]])]+cuts[2:]
        pair = read(trial, False)
        log.append([point,q,[measured(p,GRADER)['effective_edges'] for p in pair]])
        if not eligible(pair):
            continue
        global_pair = read(trial, True)
        log[-1].append([measured(p,GRADER)['effective_edges'] for p in global_pair])
        if not eligible(global_pair):
            continue
        record = dict(failure=evidence, rejected_third_seam_count=60, rejected_first_seam_count=24, candidate_log=log,
                      pieces=[dict(wkb=p.wkb_hex,**measured(p,GRADER)) for p in pair],
                      retired=[c.wkb_hex for c in cuts[:2]],
                      machining_seams=[dict(wkb=s.wkb_hex,length_mm=s.length) for s in trial])
        doc=ezdxf.new('R2018')
        doc.units=4
        doc.layers.new(LAYER,dxfattribs={'color':1})
        for c in trial:
            doc.modelspace().add_lwpolyline(c.coords,dxfattribs={'layer':LAYER})
        doc.saveas(output/'A-P09-revised-overlay.dxf')
        (output/'P09.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
        print(evidence['edges'],log,seam)
        return
    raise RuntimeError(log)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    repair(parser.parse_args().output)
