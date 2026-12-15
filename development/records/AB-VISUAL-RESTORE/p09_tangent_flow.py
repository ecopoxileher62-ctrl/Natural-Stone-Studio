"""Single support projection on the new through-stone layout."""
from p09_flow import *
from p09_bridge import OUT
from export_p09 import export,verify,PAIR,CUTS,digest
from export_p09_loss import prove,verify_proof,PROOF,check,source_parts
from math import hypot


def connect(row):
    _,v,fixed,rim,_,p05,_,bg=context()
    lines=list(map(from_wkb,row['seams']))
    y=lines[2].coords[-1]
    d=list(lines[3].coords)
    # Preserve D's first shoulder. Extend its outgoing tangent to a point
    # halfway along the return to Y. Round only the inside of the through stone.
    h=d[16]
    # Keep the existing stroke at D, build a refreshed tangent from its
    # control point to the join. The end of the return is tangent too.
    D=d[0]
    t=.365
    base=interpolated(y,D,t)
    L=dist(y,D)
    z=(base[0]+(D[1]-y[1])*12/L,base[1]-(D[0]-y[0])*12/L)
    # Same shoulder orientation as the source at D. No added turn at Z.
    cross=(h[0]-D[0])*(z[1]-D[1])-(h[1]-D[1])*(z[0]-D[0])
    line=shoulder(LineString([D,z]),dist(D,h),(-1 if cross>0 else 1)*dist(D,h)*.174)
    lines[3]=line
    q=line.coords[-2]
    u=dist(z,y)*.37
    control=interpolated(z,q,-u*.5/dist(z,q))
    # Connect from Y with a straight tangent running into a quadratic arc.
    p=interpolated(control,y,u*.5/dist(control,y))
    bend=[interpolated(interpolated(p,control,t),interpolated(control,z,t),t)
          for t in [k/16 for k in range(1,16)]]
    lines[6]=LineString([y,p,*bend,z])
    # The shoulder at Z shares its 140 mm window with the incoming bend.
    # Reuse the original E reach in millimetres, never scale it with chord length.
    from ring_edges import WINDOW
    remaining=WINDOW-LineString([p,*bend,z]).length
    assert remaining>0
    reach=.94*WINDOW
    tail=.94*remaining
    lines[4]=shoulder(LineString([lines[4].coords[0],z]),reach,-.174*reach,tail,.174*tail)
    anchors=list(map(Point,row['anchors']))
    pair=recover(rim,lines+fixed,11,anchors)[:5]
    whole=recover(bg,lines+fixed,132,anchors[:5])
    checks=[measure(p) for p in pair+whole]
    errors=[(i,m['hard_failures']) for i,m in enumerate(checks) if m['hard_failures']]
    for i,p in enumerate(whole):
        if not evaluate(p,*FIXTURE)['continuous_fit']:errors.append((i,'net stock'))
    result=dict(path=row['path'],nodes=[lines[0].coords[-1],y,z],anchors=row['anchors'],
                seams=[s.wkb_hex for s in lines],angle=min_angle(v,row['path'],lines),
                errors=errors,metrics=geometry_metrics(lines),checks=checks,deviations=continuity(lines))
    print(errors,result['metrics'],result['angle'],result['deviations'])
    return result


def run_sample(create=False):
    row=connect(json.loads((OUT/'flow.json').read_bytes())['results'][0])
    if create:
        (OUT/'joined.json').write_text(json.dumps(row,indent=2)+'\n')
    if row['errors']:return
    if create:export(OUT,candidate=row)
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
                  placement_hash=digest(OUT/PROOF),readback=verify_proof(parts,OUT,tr),
                  visual_accepted=False,released=False)
    if create:(OUT/'verified.json').write_text(json.dumps(result,indent=2)+'\n')
    else:assert json.loads(json.dumps(result))==saved
    print(result['readback'],stock['blocked'])

if __name__=='__main__':
    import sys
    run_sample('--create' in sys.argv)
