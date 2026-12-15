"""Reconstruct the fixed adjacent sample and test the new placement in DXF."""
from p09_offset import OUT,json,FIXTURE
from export_p09 import export,verify,from_wkb,digest
from export_p09_loss import prove,verify_proof,PROOF,check,source_parts


def selected():
    pool=json.loads((OUT/'projection.json').read_bytes())
    return min((r for r in pool if not r['errors'] and r['final_angle']>=45),
               key=lambda r:(len(r['skipped']),r['metrics']['longest_run_mm']['5']))


def verify_sample(create=False):
    row=selected()
    if create:
        export(OUT,candidate=row)
    result=verify(OUT,candidate=row)
    parts={k:from_wkb(m['wkb']) for k,m in result['measured'].items() if k.startswith('P09')}
    stock=check({**source_parts(),**parts},*FIXTURE)
    assert not set(parts).intersection(stock['blocked'])
    if create:
        tr=prove(parts,stock,OUT)
    else:
        saved=json.loads((OUT/'verified.json').read_bytes())
        tr=saved['placement']
    result.update(placement=tr,fixture_only=stock,actual_vendor_inputs=None,
                  placement_hash=digest(OUT/PROOF),readback=verify_proof(parts,OUT,tr))
    from math import dist
    x,y,z=row['nodes']
    gap=min(dist(x,y),dist(y,z))
    result.update(minimum_internal_link_mm=gap,passes_spacing_screen=gap>=118,
                  visual_accepted=False,released=False)
    if create:
        (OUT/'verified.json').write_text(json.dumps(result,indent=2)+'\n')
    else:
        assert json.loads(json.dumps(result))==saved
    print(result['new'],stock['blocked'],stock['legacy_disagrees'])
    for k,p in parts.items():
        print(k,round(p.area/1e6,4),round(result['readback'][k]['remaining_mm_per_side'],2))

if __name__=='__main__':
    import sys
    verify_sample('--create' in sys.argv)
