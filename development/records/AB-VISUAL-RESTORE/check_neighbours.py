"""Check frozen overlay registration, adjacent construction geometry and labels."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import ezdxf
from ezdxf.enums import TextEntityAlignment
from shapely import union_all
from shapely.geometry import LineString, Point
from shapely.ops import linemerge, polygonize_full, polylabel

from dxf_output_gate import _entity_lines, _junction_degrees
from probe_frozen_machining import DOMAIN, recover_candidate_stones
from resolve_p05 import ROOT, GRID, EPS, GRADER, LAYER, decode, measured

PROBE = ROOT/'machining-probe'
SOURCE = ROOT/'topology-repair'
REFERENCE = 'NSS-原轮廓-校验'
LABEL = 'NSS-加工编号-试验'
PAIRS = {'A': ('P05', 'P09'), 'B': ('P41', 'P35')}


def digest(path):
    # Prior Windows evidence uses CRLF. Checkouts can use LF.
    raw = path.read_bytes().replace(b'\r\n', b'\n')
    return dict(lf_sha256=sha256(raw).hexdigest(), crlf_sha256=sha256(raw.replace(b'\n', b'\r\n')).hexdigest())


def read_overlay(path):
    doc = ezdxf.readfile(path)
    assert doc.units == 4 and doc.layers.get(LAYER).color == 1
    assert all(e.dxf.layer == LAYER and not e.closed for e in doc.modelspace())
    return [LineString(_entity_lines(e)) for e in doc.modelspace()]


def load_cases(style, output, initial=False):
    group, = [g for g in json.loads((PROBE/'machining-probe.json').read_bytes()) if g['style']==style]
    original = SOURCE/f'{style}-numbered-diagnostic.dxf'
    archive = PROBE/f'{style}-machining-overlay.dxf'
    check = json.loads((PROBE/'independent-overlay-check.json').read_bytes())
    assert group['source_dxf_sha256'] in digest(original).values()
    assert all(r['overlay_sha256'] in digest(archive).values() for r in check if r['style']==style)
    parents = recover_candidate_stones(DOMAIN, original)
    legacy = iter(read_overlay(archive))
    inputs = [original, archive]
    cases = {}
    adjacent = json.loads((output/'neighbour-attempts.json').read_bytes())[style]
    for item in group['cases']+[adjacent]:
        k = item['parent']
        assert parents[k].equals(decode(item['parent_outline_wkb']))
        seams, parts = item['added_machining_seams'], item['pieces']
        if k in ('P05','P35'):
            patch = json.loads((output/f'{k}.json').read_bytes())
            assert patch['retired'] == seams[-1]['wkb']
            assert [s['wkb'] for s in seams[:-1]] == [s['wkb'] for s in patch['machining_seams'][:-1]]
            seams = patch['machining_seams']
            parts = parts[:4]+patch['replacement_pair']
        if k == 'P09' and not initial:
            patch = json.loads((output/'P09.json').read_bytes())
            assert patch['retired'] == [s['wkb'] for s in seams[:2]]
            assert all(seams[i]['wkb']==patch['machining_seams'][i]['wkb'] for i in (2,3,4))
            seams = patch['machining_seams']
            parts = patch['pieces']
        if item.get('passed_all_local_checks'):
            lines = [next(legacy) for _ in seams]
        else:
            path = output/f'{style}-{k}-overlay.dxf'
            if k == 'P09':
                path = output/('A-P09-rejected.dxf' if initial else 'A-P09-revised-overlay.dxf')
            inputs.append(path)
            lines = read_overlay(path)
        assert all(c.equals_exact(decode(s['wkb']),0) for c,s in zip(lines,seams,strict=True))
        cases[k] = (lines, [decode(p['wkb']) for p in parts])
    assert next(legacy,None) is None
    return parents, cases, {p.name:digest(p) for p in inputs}


def closed(graph, expected):
    faces, cuts, dangles, invalid = polygonize_full(graph)
    assert all(g.is_empty for g in (cuts,dangles,invalid)), (cuts.length,dangles.length,invalid.length)
    assert len(faces.geoms) == expected and all(p.is_valid and not p.interiors for p in faces.geoms)
    degrees = _junction_degrees(graph)
    assert min(degrees.values()) >= 2 and max(degrees.values()) <= 3
    return list(faces.geoms)


def validate_global(style, output):
    parents, cases, hashes = load_cases(style,output)
    seams = [s for cuts,_ in cases.values() for s in cuts]
    drawing = ezdxf.readfile(SOURCE/f'{style}-numbered-diagnostic.dxf')
    base = [LineString(_entity_lines(e)) for e in drawing.modelspace().query('LWPOLYLINE[layer=="OF-填充"]')]
    graph = union_all([DOMAIN.boundary,*base,*seams],grid_size=GRID)
    count = len(parents)+sum(len(parts)-1 for _,parts in cases.values())
    faces = closed(graph, count)
    whole = union_all(faces)
    assert whole.symmetric_difference(DOMAIN).area < EPS
    assert abs(sum(f.area for f in faces)-whole.area) < EPS
    assert abs(graph.length-sum(s.length for s in [DOMAIN.boundary,*base,*seams])) < EPS
    named = {}
    rows = {}
    for k, (cuts, pieces) in cases.items():
        local = closed(union_all([parents[k].boundary,*cuts],grid_size=GRID),len(pieces))
        assert all(not measured(p, GRADER)['hard_failures'] for p in local)
        children = {}
        for i,p in enumerate(pieces,1):
            name = f'{k}-{i:02}'
            f, = [f for f in faces if f.contains(p.representative_point())]
            delta = f.symmetric_difference(p).area
            stats = measured(f,GRADER)
            assert delta < EPS and not stats['hard_failures'], (name,delta,stats)
            children[name] = f
            local_f, = [q for q in local if q.contains(p.representative_point())]
            rows[name] = dict(**stats, local_edges=measured(local_f,GRADER)['effective_edges'], delta_mm2=delta, wkb=f.wkb_hex)
        err = parents[k].symmetric_difference(union_all(list(children.values()))).area
        assert err < EPS, (k,err)
        named.update(children)
        print(style,k,'delta',err,'edges',[rows[n]['effective_edges'] for n in children])
    assert len(set(named.values()))==len(named)
    report = dict(style=style, hashes=hashes, grid_mm=GRID, original_count=len(parents), derived_count=count,
                  machining_lengths_mm={k:sum(s.length for s in cuts) for k,(cuts,_) in cases.items()},
                  high_degree=0, uncovered_mm2=whole.symmetric_difference(DOMAIN).area,
                  pieces=rows, full_technical_pass=False, official_120m2_run=False)
    return parents, cases, named, report

def make_pair(style, parents, cases, named, output):
    a,b = PAIRS[style]
    parent_pair = [parents[k] for k in (a,b)]
    original = union_all([p.boundary for p in parent_pair])
    shared = parents[a].boundary.intersection(parents[b].boundary)
    children = {k:p for k,p in named.items() if k.split('-')[0] in (a,b)}
    # Export a noded verification copy. Never write back to a source layer.
    graph = union_all([p.boundary for p in children.values()])
    edges = {REFERENCE:[],LAYER:[]}
    for line in graph.geoms:
        mid = line.interpolate(.5,normalized=True)
        key = REFERENCE if original.distance(mid)<2*GRID else LAYER
        edges[key].append(line)
    doc=ezdxf.new('R2018')
    doc.units=4
    for layer,color in [(REFERENCE,7),(LAYER,1),(LABEL,3)]:
        doc.layers.new(layer, dxfattribs={'color':color})
    model=doc.modelspace()
    for layer,segments in edges.items():
        for s in linemerge(segments).geoms:
            model.add_lwpolyline(s.coords,dxfattribs={'layer':layer})
    for key,p in children.items():
        center=polylabel(p,tolerance=1)
        assert center.distance(p.boundary)>50
        model.add_text(key,dxfattribs={'layer':LABEL,'height':20}).set_placement(
            (center.x,center.y),align=TextEntityAlignment.MIDDLE_CENTER)
    path=output/f'{style}-pair-check.dxf'
    doc.saveas(path)
    reread=ezdxf.readfile(path)
    assert reread.units == 4
    labels=[(e.dxf.text,Point(e.dxf.align_point.x,e.dxf.align_point.y)) for e in reread.modelspace().query('TEXT')]
    assert Counter(k for k,p in labels)==Counter(children.keys())
    lines={key:[LineString(_entity_lines(e)) for e in reread.modelspace().query('LWPOLYLINE')
                if e.dxf.layer==key] for key in edges}
    all_lines=lines[REFERENCE]+lines[LAYER]
    net=union_all(all_lines)
    assert abs(net.length-sum(s.length for s in all_lines))<EPS
    recovered=closed(net,len(children))
    off=closed(union_all(lines[REFERENCE]),2)
    assert all(min(p.symmetric_difference(f).area for f in off)<EPS for p in parent_pair)
    assert original.hausdorff_distance(union_all(lines[REFERENCE]))<2*GRID
    extra=union_all(lines[LAYER])
    supplied=union_all([s for k in (a,b) for s in cases[k][0]])
    assert supplied.hausdorff_distance(extra)<2*GRID and abs(supplied.length-extra.length)<EPS
    assert shared.difference(union_all(lines[REFERENCE]).buffer(2*GRID)).length<EPS
    assert all(sum(f.contains(pt) for _,pt in labels)==1 for f in recovered)
    metrics={}
    for name,pt in labels:
        face,=[f for f in recovered if f.contains(pt)]
        assert children[name].equals(face)
        metrics[name]=measured(face,GRADER)
    interface=union_all([p for k,p in children.items() if k.startswith(a+'-')]).boundary.intersection(
        union_all([p for k,p in children.items() if k.startswith(b+'-')]).boundary)
    assert abs(interface.length-shared.length)<EPS
    contacts={}
    for k,p in children.items():
        for j,q in children.items():
            if k<j:
                length=p.boundary.intersection(q.boundary).length
                if length>0:
                    contacts[k+'/'+j]=length
    assert abs(sum(contacts.values())-extra.length-shared.length)<EPS
    print(style,'pair',len(labels),[(k,v['effective_edges'],v['hard_failures']) for k,v in metrics.items()])
    return dict(file=path.name, hashes=digest(path), labels=len(labels), raw_faces=len(recovered),
                original_faces=len(off), original_shared_mm=shared.length, added_mm=extra.length,
                added_ratio_to_original_lines=extra.length/original.length, contacts_mm=contacts,
                pair_measurements=metrics, high_degree=0, isolated_edges=0)


def run(output):
    reports=[]
    for style in 'AB':
        parents,cases,named,report=validate_global(style,output)
        report['neighbours']=make_pair(style,parents,cases,named,output)
        reports.append(report)
    (output/'readback.json').write_text(json.dumps(reports,indent=2)+'\n',encoding='utf-8')
    assert all(not v['hard_failures'] for r in reports for v in r['neighbours']['pair_measurements'].values())


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Validation requires Python assertions')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    run(parser.parse_args().output)
