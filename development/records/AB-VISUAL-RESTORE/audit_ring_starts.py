"""Regression checks and bounded ring-start sensitivity audit on saved readback."""
import argparse
from collections import Counter
import json
from pathlib import Path
from time import monotonic

from shapely.geometry import Polygon
from natural_stone_studio.core.semantic_geometry import semantic_edge_count
from check_neighbours import digest, load_cases
from resolve_p05 import decode


def audit(output):
    reports = json.loads((output/'readback.json').read_bytes())
    assert [r['style'] for r in reports]==['A','B']
    counts = {}
    start = monotonic()
    for report in reports:
        style = report['style']
        parents, cases, hashes = load_cases(style,output)
        assert hashes == report['hashes']
        pair = report['neighbours']
        assert pair['hashes']==digest(output/pair['file'])
        assert pair['labels']==pair['raw_faces']==(12 if style=='A' else 10)
        assert pair['original_faces']==2 and not pair['high_degree']
        assert not report['full_technical_pass'] and not report['official_120m2_run']
        assert report['derived_count']==(133 if style=='A' else 115)
        assert all(not p['hard_failures'] for p in pair['pair_measurements'].values())
        for k,row in report['pieces'].items():
            assert not row['hard_failures'] and 5<=row['local_edges']<=8
            assert 5<=row['effective_edges']<=8 and row['stock_fits']
            assert row['aspect_ratio']<=2.6 and row['effective_width_mm']>=200
            poly=decode(row['wkb'])
            ring=list(poly.exterior.coords)[:-1]
            assert semantic_edge_count(poly)==row['effective_edges']
            # One full cycle per polygon. The classifier normalises orientation.
            result=Counter()
            examples={}
            for i in range(len(ring)):
                if monotonic()-start>30:
                    raise TimeoutError('30 s diagnostic cap')
                value=semantic_edge_count(Polygon(ring[i:]+ring[:i]))
                result[value]+=1
                examples.setdefault(value,i)
            counts[k]=dict(histogram=dict(result), example_start_indices=examples,
                           within_gate_for_every_start=all(5<=e<=8 for e in result))
    assert len(counts)==31
    issues=[k for k,r in counts.items() if not r['within_gate_for_every_start']]
    (output/'ring-start.json').write_text(json.dumps(dict(outside_gate=issues,results=counts),indent=2)+'\n',
                                          encoding='utf-8')
    print('31 saved parts, diagnostic outliers',issues)
    print({k:r['histogram'] for k,r in counts.items() if k.startswith('P05') or k in issues})


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Validation requires Python assertions')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    audit(parser.parse_args().output)
