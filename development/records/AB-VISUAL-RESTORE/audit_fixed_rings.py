"""Compare frozen contours for every cyclic start and both winding directions."""
import json
from time import monotonic

from shapely.geometry import Polygon
from check_neighbours import ROOT, decode
from ring_edges import corners, ring_groups, geometry

SRC = ROOT/'machining-neighbours'
OUT = ROOT/'ring-curves'
FIXTURES = ('P41-03','P49-01','P49-02','P35-01')


def audit():
    src = json.loads((SRC/'readback.json').read_bytes())
    original = json.loads((SRC/'ring-start.json').read_bytes())['results']
    rows = {}
    start = monotonic()
    for report in src:
        for k, row in report['pieces'].items():
            face = decode(row['wkb'])
            pts = list(face.exterior.coords)[:-1]
            reference = corners(face)
            old = original[k]
            for key,i in old['example_start_indices'].items():
                assert geometry.semantic_edge_count(Polygon(pts[i:]+pts[:i])) == int(key)
            for ring in (pts,pts[::-1]):
                for i in range(len(ring)):
                    if monotonic()-start > 45:
                        raise TimeoutError(k)
                    if corners(Polygon(ring[i:]+ring[:i])) != reference:
                        raise AssertionError((k,i))
            assert face.wkb_hex == row['wkb']
            rows[k] = dict(legacy=old['histogram'], checked=2*len(pts),
                           edges=len(reference), corners=reference)
            if k in FIXTURES:
                rows[k]['groups'] = ring_groups(face)
    failure = json.loads((SRC/'P09.json').read_bytes())['failure']
    a,b = [decode(failure[t]) for t in ('local','full')]
    assert a.equals(b) and corners(a)==corners(b)
    results = dict(p09_original=failure['edges'],p09_repaired=[len(corners(p)) for p in (a,b)],
                   checked=sum(v['checked'] for v in rows.values()),
                   outside_gate=[k for k,v in rows.items() if not 5<=v['edges']<=8],
                   rows=rows)
    OUT.mkdir(exist_ok=True)
    (OUT/'ring-regression.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf-8')
    print(results['checked'],results['outside_gate'],[(k,v['edges']) for k,v in rows.items()])


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError("Assertions required")
    audit()
