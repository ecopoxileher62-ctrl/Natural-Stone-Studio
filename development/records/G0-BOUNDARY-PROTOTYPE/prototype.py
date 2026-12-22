"""Bounded G0 boundary-first feasibility experiment, never a product engine.

Power cells are scaffolding only. Boundary geometry stays immutable. Curved
seams are proposed once and accepted only after a global geometric check.
All failed shape checks remain visible in the report and actual CAD output.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
import sys
from time import monotonic

import numpy as np
import shapely
from shapely.affinity import scale, translate
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import polygonize_full

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent/'AB-VISUAL-RESTORE'
sys.path.insert(0, str(SOURCE))
ARCHIVE = HERE.parents[2]/'recovery/0.8.6/NSS-0.8.6-dev-reference-routing-fix.zip'
sys.path.insert(0, str(ARCHIVE/'NaturalStoneStudio-0.8.6-dev'))
from field_generator import clip
from field_balance import bend
from ring_edges import count
from natural_stone_studio.core.grading import GradeClassifier

# Diagnostic precision only, not approved production values.
GRID = 1e-5
AREA = .01


def fixtures():
    return {
        'rectangle': box(0, 0, 3000, 2000),
        'L': Polygon([(0,0),(3000,0),(3000,1200),(1500,1200),(1500,2800),(0,2800)]),
        'hole': Polygon([(0,0),(3000,0),(3000,2400),(0,2400)],
                        [[(1100,800),(1900,800),(1900,1600),(1100,1600)]]),
    }


def power_cells(centres, weights, domain):
    lo, bottom, hi, top = domain.bounds
    planes = ((centres**2).sum(axis=1)-weights)/2
    result = []
    for i, centre in enumerate(centres):
        vertices = [(lo,bottom),(hi,bottom),(hi,top),(lo,top)]
        for j in np.argsort(((centres-centre)**2).sum(axis=1)):
            if i == j:
                continue
            vertices = clip(vertices, *(centres[j]-centre), planes[j]-planes[i])
            if len(vertices) < 3:
                break
        result.append(Polygon(vertices).intersection(domain) if len(vertices)>=3 else Polygon())
    return result


def relax_centres(centres, weights, region, deadline, rounds=12):
    """Move each centre towards the centroid of its own cell.

    The grading limit is a width, not an area: a cell can carry the target
    area and still fail, because it is long and thin. Plain Voronoi centres
    produce exactly that at a concave boundary, where a cell is squeezed
    against the corner. Relaxing the centres towards their own centroids
    makes the cells rounder, which is what the width limit asks for. The
    original centres are kept when the relaxation would break a cell.
    """
    original = np.array(centres, copy=True)
    for _ in range(rounds):
        if monotonic() > deadline:
            break
        cells = power_cells(centres, weights, region)
        broken = False
        for i, cell in enumerate(cells):
            if cell.is_empty or cell.geom_type != 'Polygon' or cell.interiors:
                broken = True
                break
            centroid = np.array(cell.centroid.coords[0])
            if region.contains(Point(centroid)):
                centres[i] = centroid
        if broken:
            return original
    cells = power_cells(centres, weights, region)
    if any(cell.is_empty or cell.geom_type != 'Polygon' or cell.interiors for cell in cells):
        return original
    return centres


def scaffold(domain, n, seed, style, deadline):
    unit = sqrt(domain.area/n)
    x0, y0, _, _ = domain.bounds
    normalized = scale(translate(domain,-x0,-y0),1/unit,1/unit,origin=(0,0))
    rng = np.random.default_rng(seed)
    xmin,ymin,xmax,ymax = normalized.bounds
    centres = []
    for _ in range(n):
        pool = rng.uniform([xmin,ymin],[xmax,ymax],(256,2))
        pool = np.array([p for p in pool if normalized.contains(Point(p))])
        if not len(pool):
            raise ValueError('No interior seed candidate')
        if centres:
            distances = ((pool[:,None,:]-np.array(centres))**2).sum(axis=2).min(axis=1)
            centres.append(pool[np.argmax(distances)])
        else:
            centres.append(pool[0])
    centres = np.array(centres)
    centres = relax_centres(centres,weights=np.zeros(n),region=normalized,deadline=deadline)
    weights = np.zeros(n)
    target = np.interp(np.linspace(.065,.955,n), np.linspace(0,1,len(style['area_quantiles'])),
                       style['area_quantiles'])
    rng.shuffle(target)
    target *= n/target.sum()
    initial = power_cells(centres,weights,normalized)
    if any(p.geom_type != 'Polygon' or p.interiors for p in initial):
        raise ValueError('Disconnected or holed scaffold cell')
    from field_generator import distribution
    target = distribution(initial,style,rng)
    # A stone smaller than the 200 mm minimum width cannot pass the width
    # gate whatever shape it takes, so the smallest targets are not
    # feasible. The reference layout clamps them for the same reason.
    floor = min(1., 2.*200**2/unit**2)
    target = np.maximum(target, floor)
    target *= n/target.sum()
    # The capacity solve turns the power weights into cell areas. Its
    # sensitivity matrix has to describe how a weight moves the area of a
    # cell, and the boundary-length measure was far too weak here: for a
    # field of this density the cells share a boundary over only a small
    # part of their perimeter, so the step that the solve computed was
    # orders of magnitude too large and every damped trial was rejected.
    # The result was a layout that kept none of the requested size
    # variation: the area spread collapsed to about a fifth of the
    # profile's own spread, which is the "honeycomb" the paving shows.
    #
    # The shared-node graph is the measure the frozen G0 generator uses:
    # two cells are neighbours when they share a node, and the distance
    # between those nodes measures how strongly their areas are coupled.
    # With that matrix the same step lands the error at a small value and
    # the requested spread survives.
    from field_generator import graph
    def defects(polys):
        if any(p.geom_type!='Polygon' or p.interiors for p in polys):
            return n*10
        _,neighbours = graph(polys)
        degree = np.bincount([i for pair in neighbours.values() for i in pair],minlength=n)
        return int(np.maximum(4-degree,0).sum()+np.maximum(degree-8,0).sum())
    # The iterates are ranked by the requested sizes first and by the
    # topological defects second. The size spread is what the style profile
    # asks for, and a layout that reached it must not be thrown away
    # because its graph carries one defect: that defect is repaired by the
    # joint search and by the seed recovery, while the size spread cannot
    # be recovered once the solve is discarded. Among the iterates that
    # reached the requested sizes the cleanest graph wins, which is the
    # same choice the frozen convergence criterion makes.
    CONVERGENCE=.002
    candidates=[]
    for iteration in range(20):
        if monotonic() > deadline:
            raise TimeoutError('Scaffold budget')
        cells = power_cells(centres,weights,normalized)
        actual = np.array([p.area for p in cells])
        if min(actual) <= 1e-7:
            raise ValueError('Empty scaffold cell')
        error = sum((p.area-t)**2 for p,t in zip(cells,target))
        # The shared-node graph is only defined for simple cells. A cell
        # that the power diagram split into pieces cannot be measured that
        # way, so such an iteration is not a candidate; the layout of the
        # previous iteration is kept and the solve stops there.
        whole = all(p.geom_type=='Polygon' and not p.interiors for p in cells)
        if whole:
            # A layout is a candidate when it is whole. The requested
            # sizes are the requirement, so a layout that reached them
            # is a candidate even when its graph carries a defect: the
            # defect is repaired later, while the size spread cannot be
            # recovered once it is thrown away.
            candidates.append((defects(cells),error,cells,
                               bool(np.max(np.abs(actual-target))<CONVERGENCE)))
        else:
            break
        pts,adj = graph(cells)
        jac = np.eye(n)*.0001
        for (a,b),pair in adj.items():
            if len(pair)!=2:
                continue
            i,j = pair
            conductance = np.linalg.norm(pts[a]-pts[b])/(2*np.linalg.norm(centres[i]-centres[j]))
            jac[i,i] += conductance
            jac[j,j] += conductance
            jac[i,j] -= conductance
            jac[j,i] -= conductance
        step = np.linalg.solve(jac,target-actual)
        for damping in (1.,.5,.25,.125):
            trial = power_cells(centres,weights+damping*step,normalized)
            # A trial that splits a cell is not a layout: the shared-node
            # measure cannot be evaluated on it and the cell cannot be
            # built. Such a trial is rejected even when its areas are
            # closer to the target.
            whole = all(p.geom_type=='Polygon' and not p.interiors for p in trial)
            if whole and min(p.area for p in trial) > .02 and sum((p.area-t)**2 for p,t in zip(trial,target)) < error:
                weights += damping*step
                break
        else:
            break
    # Keep the layout that reached the requested sizes, and among those the
    # one whose graph carries the fewest defects. A layout that never
    # reached the target keeps the smallest area error.
    if not candidates:
        candidates=[(defects(initial),float('inf'),initial,False)]
    reached=[c for c in candidates if c[3]]
    if reached:
        cells=min(reached,key=lambda c:(c[0],c[1]))[2]
    else:
        cells=min(candidates,key=lambda c:(c[1],c[0]))[2]
    if any(p.geom_type != 'Polygon' or p.interiors for p in cells):
        raise ValueError('Disconnected or holed scaffold cell')
    return [translate(scale(p,unit,unit,origin=(0,0)),x0,y0) for p in cells], unit


def reconstruct(lines, domain, n):
    faces, cuts, dangles, invalid = polygonize_full(lines)
    inside = [p for p in faces.geoms if domain.covers(p.representative_point())]
    union = shapely.union_all(inside)
    errors = {
        'face_count': len(inside) != n,
        'line_fragments': cuts.length+dangles.length+invalid.length > GRID,
        'coverage': domain.difference(union).area > AREA,
        'outside': union.difference(domain).area > AREA,
        'overlap': sum(p.area for p in inside)-union.area > AREA,
        'invalid_faces': any(not p.is_valid or p.interiors for p in inside),
    }
    return inside, errors


def network(cells, domain):
    # Node all cell boundaries once. Atomic segments retain original endpoints.
    merged = shapely.union_all([p.boundary for p in cells],grid_size=GRID)
    lines = []
    for line in merged.geoms:
        coords = list(line.coords)
        lines.extend(LineString([a,b]) for a,b in zip(coords,coords[1:]) if a != b)
    return lines


def run(name, seed, output, joint=False):
    started = monotonic()
    domain = fixtures()[name]
    style = json.loads((SOURCE/'a-field/style.json').read_bytes())
    n = 38
    output.mkdir(parents=True,exist_ok=False)
    report = dict(case=name,seed=seed,stones=n,diagnostic_only=True,production_released=False,
                  hypothesis='boundary-first capacity scaffold plus canonical curved seams',
                  budget_seconds=60,grid_mm=GRID,area_tolerance_mm2=AREA,
                  original_style_sha=style['sha256'],boundary=shapely.to_geojson(domain))
    report['source_sha256'] = {str(p.relative_to(HERE.parent)):sha256(p.read_bytes()).hexdigest()
        for p in [HERE/'prototype.py',HERE/'joint_allocator.py',SOURCE/'field_generator.py',
                  SOURCE/'field_balance.py',SOURCE/'ring_edges.py',SOURCE/'a-field/style.json']}
    report['runtime'] = dict(python=sys.version,numpy=np.__version__,shapely=shapely.__version__)
    try:
        cells, unit = scaffold(domain,n,seed,style,started+40)
        (output/'scaffold.geojson').write_text(json.dumps(dict(type='GeometryCollection',
            geometries=[json.loads(shapely.to_geojson(p)) for p in cells])),encoding='utf8')
        lines = network(cells,domain)
        faces, errors = reconstruct(lines,domain,n)
        if any(errors.values()):
            raise ValueError('Invalid straight scaffold: '+str(errors))
        rng = np.random.default_rng(np.random.SeedSequence([seed,2026]))
        accepted = rejected = 0
        if joint:
            from joint_allocator import allocate
            lines, allocation = allocate(lines,faces,domain,style,unit,seed,started+60)
            report['allocation'] = allocation
        for i, line in enumerate([] if joint else lines):
            if monotonic()-started > 60:
                raise TimeoutError('Curve budget')
            if domain.boundary.buffer(GRID*2).covers(line):
                continue
            old = lines[i]
            a,b = np.array(line.coords)[[0,-1]]
            lines[i] = LineString(bend(a,b,style,rng,unit))
            _, failures = reconstruct(lines,domain,n)
            if any(failures.values()):
                lines[i] = old
                rejected += 1
            else:
                accepted += 1
        faces, errors = reconstruct(lines,domain,n)
        grader = GradeClassifier()
        failures = []
        risks = []
        for i,p in enumerate(faces):
            alternate = count(p)
            graded = grader.classify(str(i),p)
            reference = graded.measure.effective_edge_count
            if not graded.valid:
                risks.append(dict(face=i,centroid=list(p.centroid.coords[0]),reasons=graded.reasons))
            if not (5<=alternate<=8 and 5<=reference<=8):
                failures.append(dict(face=i,centroid=list(p.centroid.coords[0]),
                                     ring_edges=alternate,reference_edges=reference))
        degrees = Counter(tuple(p) for line in lines for p in (line.coords[0],line.coords[-1]))
        report.update(version=2 if joint else 1,geometry_errors=errors,shape_failures=failures,
                      legacy_classifier_risks=risks,
                      four_way_nodes=[p for p,k in degrees.items() if k>=4],
                      accepted_curves=accepted,rejected_curves=rejected,
                      geometry_pass=not any(errors.values()),
                      shape_pass=not failures,areas_mm2=[p.area for p in faces])
        report['candidate_pass'] = report['geometry_pass'] and report['shape_pass'] and not report['four_way_nodes'] and not risks
        report['unverified'] = ['visual_style_acceptance','neck_width','acute_wedges',
                                'single_stone_stock_fit','thickness','batch_nesting',
                                'CAD_roundtrip','other_boundary_classes','production_tolerances']
        import ezdxf
        doc = ezdxf.new('R2018')
        doc.units = 4
        for line in lines:
            doc.modelspace().add_lwpolyline(list(line.coords))
        doc.saveas(output/'diagnostic.dxf')
        (output/'geometry.json').write_text(json.dumps(dict(boundary=json.loads(shapely.to_geojson(domain)),
                       lines=[list(line.coords) for line in lines]),allow_nan=False),encoding='utf8')
    except Exception as exc:
        report.update(candidate_pass=False,error=type(exc).__name__+': '+str(exc))
    report['elapsed_seconds'] = monotonic()-started
    (output/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf8')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case',choices=fixtures(),required=True)
    parser.add_argument('--seed',type=int,default=43)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--joint',action='store_true')
    args = parser.parse_args()
    report = run(args.case,args.seed,args.output,args.joint)
    print(json.dumps(report))
    sys.exit(0 if report['candidate_pass'] else 2)
