"""Export the P09-only overlay, pair and readback manifest. No production writes."""
from itertools import combinations
import json
from time import monotonic

import ezdxf
from ezdxf.enums import TextEntityAlignment
from shapely import from_wkb, union_all
from shapely.geometry import Polygon, Point
from shapely.ops import polylabel

from check_neighbours import (DOMAIN, GRID, EPS, LABEL, LAYER, SOURCE, closed, digest,
                              read_overlay, load_cases)
from curve_machining import SRC, read, partition, measure, geometry_metrics, neighbours
from p09_curves import BASE, DEST, context, recover, min_angle
from ring_edges import corners

PAIR='A-pair-check.dxf'
CUTS='P09-cuts-only.dxf'


def selected():
    test=json.loads((DEST/'tangent.json').read_bytes())
    row=test if not test['errors'] else json.loads((DEST/'shoulders.json').read_bytes())
    if row['errors']:
        raise ValueError('Candidate did not pass, retain previous six-piece archive')
    return row


def export(folder,*,candidate=None):
    row=selected() if candidate is None else candidate
    if row.get('errors'):
        raise ValueError('Rejected machining candidate')
    lines=list(map(from_wkb,row['seams']))
    doc=ezdxf.readfile(BASE/PAIR)
    model=doc.modelspace()
    ref,old,labels=read(doc)
    previous=partition(ref,old,labels)
    p09=union_all([p for k,p in previous.items() if k.startswith('P09')])
    retained=[]
    for e in list(model):
        if e.dxf.layer==LABEL and e.dxf.text.startswith('P09'):
            model.delete_entity(e)
        elif e.dxf.layer==LAYER:
            from shapely.geometry import LineString
            path=LineString(e.get_points('xy'))
            if p09.contains(path.interpolate(.5,normalized=True)):
                model.delete_entity(e)
            else:
                retained.append(path)
    plates=recover(ref,lines+retained,11,list(map(Point,row['anchors'])))
    overlay=ezdxf.new('R2018')
    overlay.units=4
    overlay.layers.new(LAYER,dxfattribs={'color':1})
    for line in lines:
        for space in [model,overlay.modelspace()]:
            space.add_lwpolyline(line.coords,dxfattribs={'layer':LAYER})
    for i,part in enumerate(plates[:5],1):
        point=polylabel(part,tolerance=.5)
        assert point.distance(part.boundary)>75
        model.add_text(f'P09-R{i:02}',dxfattribs={'layer':LABEL,'height':20}).set_placement(
            (point.x,point.y),align=TextEntityAlignment.MIDDLE_CENTER)
    overlay.saveas(folder/CUTS)
    doc.saveas(folder/PAIR)


def directed_check(p):
    start=corners(p)
    ring=list(p.exterior.coords)[:-1]
    for points in (ring,ring[::-1]):
        for i in range(len(ring)):
            assert corners(Polygon(points[i:]+points[:i]))==start
    return len(ring)*2


def verify(folder,cycles=True,*,candidate=None):
    row=selected() if candidate is None else candidate
    if row.get('errors'):
        raise ValueError('Rejected machining candidate')
    parent,pts,fixed,rim,prior,p05,amplitudes,background=context()
    original,_,source_hashes=load_cases('A',SRC)
    doc=ezdxf.readfile(folder/PAIR)
    ref,all_lines,labels=read(doc)
    additional=read_overlay(folder/CUTS)
    assert [s.wkb_hex for s in additional]==row['seams']
    assert [s.wkb for s in all_lines]==[s.wkb for s in fixed+additional]
    assert [s.wkb for s in rim]==[s.wkb for s in ref]
    old_labels=read(ezdxf.readfile(BASE/PAIR))[2]
    expected=set(p05)|{f'P09-R{i:02}' for i in range(1,6)}
    assert set(labels)==expected and all(labels[k]==old_labels[k] for k in p05)
    pair=partition(ref,all_lines,labels)
    assert all(pair[k].equals(p05[k]) for k in p05)
    assert len(closed(union_all(ref),2))==2
    owners=neighbours(additional,pair)
    assert all(k.startswith('P09-R') for side in owners for k in side)
    assert abs(sum(pair[i].boundary.intersection(pair[j].boundary).length
                   for i,j in combinations(sorted(expected-set(p05)),2))-
               sum(s.length for s in additional))<EPS
    assert union_all([v for k,v in pair.items() if k.startswith('P09')]).equals(parent)
    interface=parent.boundary.intersection(union_all(list(p05.values())).boundary)
    assert abs(interface.length-1020.326)<EPS
    assert all(sum(f.contains(pt) for pt in labels.values())==1 for f in pair.values())
    # Include legacy M26 by its prior geometry and read back the complete network.
    previous=json.loads((BASE/'overlay-regression.json').read_bytes())
    old=previous['reports'][0]
    other={k:from_wkb(m['wkb']) for k,m in old['machined'].items() if k.startswith('M26')}
    markers={**labels,**{k:p.representative_point() for k,p in other.items()}}
    graph=union_all(background+additional+fixed,grid_size=GRID)
    assert abs(graph.length-sum(p.length for p in background+additional+fixed))<EPS
    faces=closed(graph,132)
    footprint=union_all(faces)
    assert footprint.symmetric_difference(DOMAIN).area<EPS
    assert abs(sum(f.area for f in faces)-footprint.area)<EPS
    registered={}
    results={}
    start=monotonic()
    for k,point in markers.items():
        f,=[f for f in faces if f.contains(point)]
        registered[k]=f
        prior_piece=pair[k] if k in pair else other[k]
        delta=prior_piece.symmetric_difference(f).area
        assert delta<EPS
        if k.startswith(('M26','P05')):
            assert f.symmetric_difference(from_wkb(old['machined'][k]['wkb'])).area<EPS
        report=measure(f)
        assert not report['hard_failures'],(k,report)
        if k in pair:
            direct=measure(pair[k])
            assert not direct['hard_failures'],(k,direct)
            report['pair_measurement']=direct
        if cycles:
            report['directed_starts']=directed_check(f)
            if monotonic()-start>45:
                raise TimeoutError(k)
        results[k]=dict(**report,wkb=f.wkb_hex,label=list(point.coords[0]),pair_delta_mm2=delta)
    assert len(set(registered.values()))==15
    coverage={}
    for prefix in ('P05','P09','M26'):
        group=union_all([f for k,f in registered.items() if k.startswith(prefix)])
        coverage[prefix]=group.symmetric_difference(original[prefix]).area
        assert coverage[prefix]<EPS
    old_p09=[s for s in prior if parent.contains(s.interpolate(.5,normalized=True))]
    hashes={name:digest(folder/name) for name in (PAIR,CUTS)}
    b=previous['reports'][1]
    assert digest(BASE/'B-cuts-only.dxf')==b['added_only']
    assert digest(BASE/'B-pair-check.dxf')==json.loads((BASE/'B-readback.json').read_bytes())['candidate']
    before=geometry_metrics(old_p09)
    after=geometry_metrics(additional)
    assert after['added_length_mm']<before['added_length_mm']
    assert all(after['longest_run_mm'][key]<v for key,v in before['longest_run_mm'].items())
    return dict(parent='P09',source=digest(BASE/PAIR),hashes=hashes,source_hashes=source_hashes,
                p05_shared_mm=interface.length,owners=owners,old=before,new=after,
                junction_min_angle=min_angle(pts,row['path'],additional),
                previous_parts=6,new_parts=5,paired_labels=len(pair),whole_faces=len(faces),
                coverage_delta_mm2=coverage,measured=results,unchanged_B=b['added_only'],
                published_for_construction=False,formal_generation=False)


def main():
    if (DEST/PAIR).exists():
        raise FileExistsError('Use a fresh P09 output folder')
    export(DEST)
    report=verify(DEST)
    (DEST/'verified.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print('A verified',report['whole_faces'],report['paired_labels'],report['coverage_delta_mm2'],
          sum(m['directed_starts'] for m in report['measured'].values()))
    for k,m in report['measured'].items():
        if k.startswith('P09'):
            print(k,round(m['area_mm2']),m['effective_edges'],m['circular_edges'],
                  round(m['effective_width_mm'],1),round(m['aspect_ratio'],2),m['stock_fit']['best_violation'])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()
