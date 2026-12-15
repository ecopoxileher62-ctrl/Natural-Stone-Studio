"""Check a single finished outline per blank. Loss inputs are per side, in mm."""
import argparse
import json
from math import isfinite
from pathlib import Path
from hashlib import sha256

from shapely import from_wkb
from natural_stone_studio.fabrication import Stock, cutting_manifest
from stock_fit_continuous import exact_stock_fit
from p09_sectors import BASE, DEST, ROOT

HERE=ROOT/'p09-loss'
FIXTURE=(5.,10.)  # 0.8.6 test_cutting_export_destination, not a vendor specification.


def source_parts():
    first=json.loads((DEST/'verified.json').read_bytes())['measured']
    second=json.loads((BASE/'overlay-regression.json').read_bytes())['reports'][1]['machined']
    assert len(first)==len(second)==15 and set(first).isdisjoint(second)
    return {k:from_wkb(m['wkb']) for k,m in {**first,**second}.items()}


def usable(kerf,trim):
    if any(not isfinite(v) or v<0 for v in (kerf,trim)):
        raise ValueError('Invalid allowance')
    return Stock(1200.,600.,kerf,trim).usable()


def evaluate(p,kerf,trim):
    length,width=usable(kerf,trim)
    fit=exact_stock_fit(list(p.exterior.coords)[:-1],length,width,tolerance=0)
    # Uniform deduction adds the same constant to the two constraint errors.
    # The minimizing rotation is therefore unchanged.
    margin=-fit.best_violation
    legacy=cutting_manifest({'part':p},{'part':'part'},Stock(1200.,600.,kerf,trim))['stones'][0]
    return dict(usable_mm=[length,width],angle_deg=fit.best_rotation_degrees,
                box_mm=[fit.bounding_width,fit.bounding_height],slack_mm=margin,
                max_combined_per_side_mm=kerf+trim+margin/2,continuous_fit=fit.fits,
                manifest_box_mm=[legacy['length_mm'],legacy['width_mm']],
                manifest_fit=bool(legacy['fits_stock']))


def check(parts,kerf,trim):
    rows={k:evaluate(p,kerf,trim) for k,p in sorted(parts.items())}
    return dict(kerf_mm_per_side=kerf,trim_mm_per_side=trim,parts=rows,
                blocked=[k for k,v in rows.items() if not v['continuous_fit']],
                legacy_disagrees=[k for k,v in rows.items() if v['continuous_fit']!=v['manifest_fit']],
                fabrication_released=False)


def baseline():
    parts=source_parts()
    original=check(parts,0.,0.)
    stress=check(parts,*FIXTURE)
    key='P09-R05'
    limit=original['parts'][key]['max_combined_per_side_mm']
    sides={str(d):evaluate(parts[key],d,0.) for d in (limit-.001,limit+.001)}
    assert [v['continuous_fit'] for v in sides.values()]==[True,False]
    assert all(abs(original['parts'][k]['max_combined_per_side_mm']-
                   stress['parts'][k]['max_combined_per_side_mm'])<1e-7 for k in parts)
    import natural_stone_studio.fabrication as fabrication
    result=dict(source_sha256=sha256(Path(fabrication.__file__).read_bytes()).hexdigest(),
                actual_vendor_inputs=None,nominal=original,fixture_only=stress,
                r05_limit_sensitivity=sides)
    HERE.mkdir(exist_ok=False)
    (HERE/'baseline.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print('limit per side',limit,'fixture blocked',stress['blocked'],
          'nominal legacy mismatch',original['legacy_disagrees'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline',action='store_true')
    parser.add_argument('--kerf',type=float)
    parser.add_argument('--trim',type=float)
    parser.add_argument('--revised',action='store_true')
    args=parser.parse_args()
    if args.baseline:
        if args.revised or args.kerf is not None or args.trim is not None:
            parser.error('baseline takes no further inputs')
        baseline()
        return
    if args.kerf is None or args.trim is None:
        parser.error('supply both kerf and trim explicitly')
    parts=source_parts()
    if args.revised:
        rows=json.loads((HERE/'verified.json').read_bytes())['measured']
        for k,m in rows.items():
            if k.startswith('P09-'):
                parts[k]=from_wkb(m['wkb'])
    print(json.dumps(check(parts,args.kerf,args.trim),indent=2))


if __name__=='__main__':
    main()
