"""Export separate machining-only layers and independently register on frozen CAD."""
import json
from time import monotonic

import ezdxf
from shapely import union_all
from shapely.geometry import LineString, Polygon

from audit_fixed_rings import OUT, SRC
from check_neighbours import (DOMAIN, GRID, PAIRS, SOURCE, decode, closed, digest,
                              load_cases, read_overlay)
from curve_machining import EPS, LAYER, check, measure, partition, read
from dxf_output_gate import _entity_lines
from ring_edges import corners

TARGET = OUT/'preflight'


def export_and_check(style,folder=TARGET):
    parent, cases, hashes = load_cases(style,SRC)
    saved=json.loads((folder/f'{style}-readback.json').read_bytes())
    assert check(style,folder,internal=True)==saved
    ref,paths,labels=read(ezdxf.readfile(folder/f'{style}-pair-check.dxf'))
    # Keep additions independent. Do not include original contours or labels.
    output=folder/f'{style}-cuts-only.dxf'
    doc=ezdxf.new('R2018')
    doc.units=4
    doc.layers.new(LAYER,dxfattribs={'color':1})
    for path in paths:
        doc.modelspace().add_lwpolyline(path.coords,dxfattribs={'layer':LAYER})
    doc.saveas(output)
    additions=read_overlay(output)
    assert [p.wkb for p in paths]==[p.wkb for p in additions]
    named=partition(ref,additions,labels)
    control,=[k for k in cases if k not in PAIRS[style]]
    previous=json.loads((SRC/'readback.json').read_bytes())
    old=next(r for r in previous if r['style']==style)
    assert old['hashes']==hashes
    for i,p in enumerate(cases[control][1],1):
        named[f'{control}-{i:02}']=p
    assert set(named)==set(old['pieces'])
    drawing=ezdxf.readfile(SOURCE/f'{style}-numbered-diagnostic.dxf')
    orig=[LineString(_entity_lines(e)) for e in drawing.modelspace().query('LWPOLYLINE[layer=="OF-填充"]')]
    lines=[DOMAIN.boundary,*orig,*cases[control][0],*additions]
    graph=union_all(lines,grid_size=GRID)
    assert abs(graph.length-sum(c.length for c in lines))<EPS
    faces=closed(graph,old['derived_count'])
    whole=union_all(faces)
    assert whole.symmetric_difference(DOMAIN).area<EPS
    assert abs(sum(f.area for f in faces)-whole.area)<EPS
    rows={}
    reconstructed={}
    for name,p in named.items():
        f,=[f for f in faces if f.contains(p.representative_point())]
        assert p.symmetric_difference(f).area<EPS
        if name in labels:
            assert f.contains(labels[name])
        row=measure(f)
        rows[name]=dict(**row,wkb=f.wkb_hex)
        reconstructed[name]=f
    errors={}
    for key in cases:
        footprint=union_all([p for k,p in reconstructed.items() if k.startswith(key+'-')])
        errors[key]=footprint.symmetric_difference(parent[key]).area
        assert errors[key]<EPS
    return dict(style=style,hashes=hashes,added_only=digest(output),grid_mm=GRID,
                covered_mm2=whole.area,total_faces=len(faces),machined=rows,
                coverage_delta_mm2=errors,pair_labels=len(labels),untouched_control=control,
                full_release=False)


def audit(reports,folder):
    start=monotonic()
    tested=0
    failures={}
    for report in reports:
        for name,row in report['machined'].items():
            if row['hard_failures']:
                failures[name]=row['hard_failures']
            poly=decode(row['wkb'])
            pts=list(poly.exterior.coords)[:-1]
            reference=corners(poly)
            for ring in (pts,pts[::-1]):
                for i in range(len(ring)):
                    if monotonic()-start>45:
                        raise TimeoutError(name)
                    assert reference==corners(Polygon(ring[i:]+ring[:i])),(name,i)
                    tested+=1
            row['verified_representations']=len(pts)*2
    result=dict(reports=reports,representations=tested,failures=failures,formal_generation=False)
    (folder/'overlay-regression.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(tested,failures)
    return failures


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    blocked=audit([export_and_check(s) for s in 'AB'],TARGET)
    if blocked:
        print('BLOCKED',blocked)
