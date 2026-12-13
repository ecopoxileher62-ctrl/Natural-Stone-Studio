"""Read-only stock cutting gate for final paving polygons exported as GeoJSON.

Expected root metadata: {"units":"mm","type":"FeatureCollection","features":[...]}
Each Feature MUST contain Polygon geometry with XY coordinates in millimetres.
This gate checks stock envelope ONLY; it does not certify CAD topology, edge
counts, joints, numbering or full construction compliance.
"""
import argparse
import json
from pathlib import Path

from stock_fit_continuous import exact_stock_fit


class InputError(ValueError):
    pass


def audit_feature_collection(document, *, length=1200.0, width=600.0):
    if not isinstance(document, dict) or document.get('type') != 'FeatureCollection':
        raise InputError('Expected GeoJSON FeatureCollection')
    if document.get('units') != 'mm':
        raise InputError('Explicit units=mm is required; refuse unverified scaling')
    features = document.get('features')
    if not isinstance(features, list) or not features:
        raise InputError('Nonempty features array required')
    if not (length > 0 and width > 0):
        raise InputError('Stock dimensions must be positive')
    import numpy as np
    rows=[]
    seen=set()
    for index, feature in enumerate(features):
        if not isinstance(feature, dict) or feature.get('type') != 'Feature':
            raise InputError(f'Feature {index}: expected Feature')
        geom=feature.get('geometry') or {}
        if geom.get('type') != 'Polygon':
            raise InputError(f'Feature {index}: expected Polygon, not {geom.get("type")}')
        rings=geom.get('coordinates')
        if not isinstance(rings, list) or not rings or not isinstance(rings[0], list):
            raise InputError(f'Feature {index}: invalid Polygon rings')
        ring=np.asarray(rings[0], dtype=float)
        if ring.ndim!=2 or ring.shape[1]!=2 or len(ring)<4 or not np.isfinite(ring).all():
            raise InputError(f'Feature {index}: invalid XY ring')
        if not np.array_equal(ring[0],ring[-1]):
            raise InputError(f'Feature {index}: unclosed outline')
        piece_id=str((feature.get('properties') or {}).get('piece_id',feature.get('id',index)))
        if piece_id in seen:
            raise InputError(f'Duplicate piece ID: {piece_id}')
        seen.add(piece_id)
        if len(rings)>1:
            raise InputError(f'Feature {index}: holes require a separate topology gate')
        try:
            from shapely.geometry import Polygon
            polygon=Polygon(ring)
            if not polygon.is_valid or polygon.area<=0:
                raise InputError(f'Feature {index}: invalid or zero-area polygon')
            area=float(polygon.area)
        except ImportError:
            # Unlike the stock hull solver, reliable topology validation requires
            # Shapely. Fail closed, never silently mark an invalid polygon as passing.
            raise InputError('Shapely is required for Polygon validity checks')
        fit=exact_stock_fit(ring[:-1],length=length,width=width)
        rows.append({
            'piece_id':piece_id,'area_mm2':round(area,6),
            'fits_stock':bool(fit.fits),
            'best_angle_degrees':round(fit.best_rotation_degrees,8),
            'best_width_mm':round(fit.bounding_width,6),
            'best_height_mm':round(fit.bounding_height,6),
            'minimum_max_excess_mm':round(fit.best_violation,6),
            'area_over_stock':area>length*width+1e-7,
        })
    failed=[r['piece_id'] for r in rows if not r['fits_stock']]
    return {
        'gate':'STOCK_CUTTING_ENVELOPE_ONLY',
        'units':'mm', 'stock_mm':[length,width],
        'checked_count':len(rows), 'passed_count':len(rows)-len(failed),
        'failed_count':len(failed), 'failed_piece_ids':failed,
        'passed':not failed,
        'full_construction_approved':False,
        'details':rows,
    }


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('geojson',type=Path)
    p.add_argument('--length',type=float,default=1200)
    p.add_argument('--width',type=float,default=600)
    p.add_argument('--report',type=Path)
    args=p.parse_args(argv)
    try:
        report=audit_feature_collection(json.loads(args.geojson.read_text(encoding='utf-8')),
                                         length=args.length,width=args.width)
    except (InputError, ValueError, TypeError, KeyError) as exc:
        print(json.dumps({'gate':'STOCK_CUTTING_ENVELOPE_ONLY','passed':False,'error':str(exc)},ensure_ascii=False))
        return 2
    result=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
    print(result)
    if args.report:
        args.report.write_text(result,encoding='utf-8')
    return 0 if report['passed'] else 1

if __name__=='__main__':
    raise SystemExit(main())