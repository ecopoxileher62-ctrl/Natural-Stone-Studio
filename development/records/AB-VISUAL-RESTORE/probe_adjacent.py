"""One bounded machining attempt for each fixed second parent, no layout generation."""
import argparse
import json
from pathlib import Path

import ezdxf
from shapely.geometry import MultiPoint
from probe_frozen_machining import DOMAIN, Search, recover_candidate_stones
from resolve_p05 import ROOT, GRADER, LAYER, eligible, noded
from dxf_output_gate import _junction_degrees
from shapely.ops import polygonize


def run(output):
    records = {}
    for style, base, target in [('A','P05','P09'), ('B','P41','P35')]:
        path = ROOT/'topology-repair'/f'{style}-numbered-diagnostic.dxf'
        faces = recover_candidate_stones(DOMAIN, path)
        shared = {k: faces[base].boundary.intersection(v.boundary).length
                  for k, v in faces.items() if k != base}
        assert max(shared, key=shared.get) == target
        lines = ezdxf.readfile(path).modelspace().query('LWPOLYLINE[layer=="OF-填充"]')
        points = [list(e.get_points('xy'))[i] for e in lines for i in (0,-1)]
        planner = Search(GRADER, MultiPoint(points + list(DOMAIN.exterior.coords)))
        pieces, cuts = planner.plan(faces[target])
        graph = noded(faces[target], cuts)
        recovered = list(polygonize(graph))
        passed = (len(recovered) == len(pieces) and eligible(recovered)
                  and max(_junction_degrees(graph).values()) <= 3
                  and all(not m['hard_failures'] for _, m in pieces))
        records[style] = dict(parent=target, adjacent_to=base, shared_mm=shared[target],
                              attempts=planner.trials, stop=planner.stop, passed=passed,
                              parent_outline_wkb=faces[target].wkb_hex,
                              pieces=[dict(wkb=p.wkb_hex, **m) for p,m in pieces],
                              added_machining_seams=[dict(wkb=c.wkb_hex,length_mm=c.length) for c in cuts])
        print(style, target, planner.trials, passed, [(m['effective_edges'],m['hard_failures']) for _,m in pieces])
        if passed:
            doc = ezdxf.new('R2018')
            doc.units = 4
            doc.layers.new(LAYER, dxfattribs={'color':1})
            for c in cuts:
                doc.modelspace().add_lwpolyline(c.coords, dxfattribs={'layer':LAYER})
            name = 'A-P09-rejected.dxf' if target=='P09' else f'{style}-{target}-overlay.dxf'
            doc.saveas(output/name)
    (output/'neighbour-attempts.json').write_text(json.dumps(records, indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    run(parser.parse_args().output)
