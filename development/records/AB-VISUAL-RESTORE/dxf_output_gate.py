"""Fail-closed DXF output preflight for Natural Stone Studio.

Read actual CAD single shared seams, reconstruct enclosed faces, audit 0.8.6
engineering layer requirements, fit original stone stock continuously, and keep
construction approval FALSE until every independent quality gate is integrated.

This is a standalone post-export CAD validation adapter; it does not change the
product wheel, accept a raster as CAD, or redraw existing stones.
"""
import argparse
import json
import math
from collections import Counter
from pathlib import Path

import ezdxf
from shapely.geometry import LineString, Polygon
from shapely.ops import polygonize, unary_union
from stock_fit_continuous import exact_stock_fit

BOUNDARY_LAYER = '0A-景观主线'
SEAM_LAYER = 'OF-填充'
NUMBER_LAYER = '0F-铺装编号'
COLORS = {BOUNDARY_LAYER: 4, SEAM_LAYER: 251, NUMBER_LAYER: 7}


class InvalidDXF(ValueError):
    """CAD is malformed or cannot be used for an unambiguous construction audit."""


def _entity_lines(entity):
    """Return coordinates as a single shared polyline; reject unsupported bulges.

    Bulges require exact arc tessellation; interpreting them as chords would
    silently change original geometry. This adapter intentionally fails shut.
    """
    if entity.dxftype() != 'LWPOLYLINE':
        raise InvalidDXF(f'Unsupported geometry entity: {entity.dxftype()}')
    if any(abs(float(p[4])) > 1e-12 for p in entity.get_points('xyseb')):
        raise InvalidDXF('Bulged LWPOLYLINE requires true arc geometry processing')
    coords = [(float(x), float(y)) for x, y in entity.get_points('xy')]
    if len(coords) < 2 or any(not (math.isfinite(x) and math.isfinite(y)) for x, y in coords):
        raise InvalidDXF('Nonfinite or undersized polyline')
    if len(set(coords)) < 2:
        raise InvalidDXF('Degenerate zero-length polyline')
    return coords


def _seam_signature(points):
    f = tuple(points)
    return min(f, f[::-1])


def _collect(drawing):
    if drawing.header.get('$INSUNITS') != 4:
        raise InvalidDXF('DXF $INSUNITS must be 4 (millimetres), not inferred from scale')
    for layer, expected in COLORS.items():
        if layer not in drawing.layers:
            raise InvalidDXF('Missing layer '+layer)
        if int(drawing.layers.get(layer).color) != expected:
            raise InvalidDXF(f'Wrong ACI on {layer}: expected {expected}')
    outlines, seams, number_entities = [], [], []
    signatures = set()
    duplicate = 0
    unsupported=[]
    for entity in drawing.modelspace():
        layer=entity.dxf.layer
        if layer == BOUNDARY_LAYER:
            if entity.dxftype() != 'LWPOLYLINE':
                unsupported.append(f'{layer}/{entity.dxftype()}');continue
            points = _entity_lines(entity)
            if not entity.closed:
                raise InvalidDXF('Boundary must be a closed LWPOLYLINE')
            outlines.append(points)
        elif layer == SEAM_LAYER:
            if entity.dxftype() != 'LWPOLYLINE':
                unsupported.append(f'{layer}/{entity.dxftype()}');continue
            points=_entity_lines(entity)
            if entity.closed:
                raise InvalidDXF('Internal shared seam must be an independent open PL')
            signature=_seam_signature(points)
            if signature in signatures:
                duplicate += 1
            signatures.add(signature)
            seams.append(points)
        elif layer == NUMBER_LAYER:
            number_entities.append(entity)
        else:
            unsupported.append(f'{layer}/{entity.dxftype()}')
    if unsupported:
        raise InvalidDXF('Unsupported or extra drawing entities: '+', '.join(sorted(set(unsupported))[:8]))
    if len(outlines)!=1:
        raise InvalidDXF('Expected exactly one closed outer boundary polyline')
    poly=Polygon(outlines[0])
    if not poly.is_valid or poly.is_empty or poly.area<=0:
        raise InvalidDXF('Invalid outer boundary')
    if not seams:
        raise InvalidDXF('No internal shared seams')
    return poly, seams, number_entities, duplicate


def _junction_degrees(noded):
    """Count graph degrees from noded segment endpoints, not drawing point samples."""
    components = [noded] if noded.geom_type=='LineString' else list(noded.geoms)
    degree=Counter()
    for line in components:
        if line.geom_type != 'LineString' or line.length<=1e-9:
            continue
        a,b=line.coords[0],line.coords[-1]
        # Coordinate quantization only for degree counting, not for polygons.
        degree[(round(a[0],6),round(a[1],6))]+=1
        degree[(round(b[0],6),round(b[1],6))]+=1
    return degree


def inspect_dxf(path, *, stock_length=1200.0, stock_width=600.0,
                expected_faces=None, area_abs_tolerance=0.01):
    if stock_length<=0 or stock_width<=0:
        raise InvalidDXF('Stock length and width must be positive')
    try:
        doc=ezdxf.readfile(str(path))
    except Exception as exc:
        raise InvalidDXF('Unreadable DXF: '+str(exc)) from exc
    boundary,seams,numbers,duplicates=_collect(doc)
    # Line segments are noded by unary_union; doing so may reveal crossings.
    lines=[LineString(boundary.exterior.coords)]+[LineString(p) for p in seams]
    noded=unary_union(lines)
    faces=list(polygonize(noded))
    inside=[]
    outside_area=0.0
    for f in faces:
        if boundary.covers(f.representative_point()):
            inside.append(f)
        else:
            outside_area+=f.area
    # Do NOT confuse total area alone with exact, disjoint boundary coverage.
    union=unary_union(inside) if inside else Polygon()
    missing_area=boundary.difference(union).area
    over_area=union.difference(boundary).area
    degrees=_junction_degrees(noded)
    # Count degree>=4 nodes as a conservative failure; boundary terminal special
    # cases are retained for further full topology review.
    high_degree=sum(1 for d in degrees.values() if d>=4)
    high_nodes=[list(p) for p,d in degrees.items() if d>=4][:20]
    stock=[]
    for i,face in enumerate(inside,1):
        fit=exact_stock_fit(list(face.exterior.coords)[:-1],length=stock_length,width=stock_width)
        stock.append({'face':i,'area_mm2':round(face.area,6),'fits_stock':bool(fit.fits),
                      'excess_mm':round(float(fit.best_violation),6)})
    text_count=sum(e.dxftype() in ('TEXT','MTEXT','ATTRIB') for e in numbers)
    # The numbering layer alone does not prove a usable numbering scheme.
    number_fail=len(numbers)!=len(inside) or text_count!=len(inside)
    problems=[]
    if duplicates:problems.append('DUPLICATED_SEAM_ENTITIES')
    if high_degree:problems.append('FOUR_OR_MORE_WAY_NODES')
    if missing_area>area_abs_tolerance or over_area>area_abs_tolerance:
        problems.append('INCOMPLETE_OR_EXCESSIVE_FACE_COVERAGE')
    if expected_faces is not None and len(inside)!=expected_faces:
        problems.append('FACE_COUNT_DIFFERS_FROM_SOURCE_GEOMETRY')
    if any(not r['fits_stock'] for r in stock):problems.append('STOCK_FIT_FAILED')
    if number_fail:problems.append('NUMBERING_MISSING_OR_INCOMPLETE')
    result={
        'gate':'DXF_CAD_PREFLIGHT_V1','source':str(path), 'units':'mm',
        'stock_mm':[stock_length,stock_width],
        'boundary_area_mm2':round(boundary.area,6),'seam_entities':len(seams),
        'duplicate_seam_entities':duplicates,'enclosed_faces':len(inside),
        'outside_polygonized_area_mm2':round(outside_area,6),
        'uncovered_area_mm2':round(missing_area,6),
        'excess_area_mm2':round(over_area,6),
        'nodes_degree_four_plus':high_degree,'sample_four_way_nodes':high_nodes,
        'number_entities':len(numbers),'text_number_entities':text_count,
        'stock_fit_pass':sum(r['fits_stock'] for r in stock),
        'stock_fit_fail':sum(not r['fits_stock'] for r in stock),
        'problems':problems,
        'preflight_passed':not problems,
        'full_construction_approved':False,
        'not_yet_checked':['true-effective-edge-count','minimum-effective-neck-width',
            'shared-seam-owner-uniqueness','numbering-prefix-semantics',
            'joint-style-visual-regression','full-software-user-workflow'],
    }
    return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dxf',type=Path)
    parser.add_argument('--expected-faces',type=int)
    parser.add_argument('--stock-length',type=float,default=1200)
    parser.add_argument('--stock-width',type=float,default=600)
    parser.add_argument('--report',type=Path)
    args=parser.parse_args(argv)
    try:
        report=inspect_dxf(args.dxf,stock_length=args.stock_length,
           stock_width=args.stock_width,expected_faces=args.expected_faces)
    except (InvalidDXF,ValueError,TypeError) as exc:
        report={'gate':'DXF_CAD_PREFLIGHT_V1','preflight_passed':False,
                'full_construction_approved':False,'error':str(exc)}
        code=2
    else:
        code=0 if report['preflight_passed'] else 1
    output=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
    print(output)
    if args.report:
        args.report.write_text(output,encoding='utf-8')
    return code

if __name__=='__main__':
    raise SystemExit(main())