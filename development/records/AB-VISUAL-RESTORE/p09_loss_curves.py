"""Single endpoint-preserving transitions on the two remaining straight spans."""
import json
from time import monotonic
from shapely import from_wkb

from p09_stock_loss import HERE
from p09_support import fixture,inspect
from p09_shoulders import shoulder
from p09_curves import recover,headroom
from curve_machining import geometry_metrics


def run():
    fx=fixture()
    _,fixed,rim,_,_,_,_,anchors,_=fx
    row=json.loads((HERE/'transfer.json').read_bytes())
    assert not row['errors']
    lines=list(map(from_wkb,row['seams']))
    base=lines.copy()
    initial=recover(rim,lines+fixed,11,anchors)
    log=[]
    start=monotonic()
    for i in [0,3]:
        trial=lines.copy()
        s=lines[i]
        # Remain inside the material support half-plane. At most 140 mm
        # of cumulative arc is available at either end, including the rim.
        if i==0:
            trial[i]=shoulder(s,22,1.65,134,14.6)
        else:
            length=.75*headroom(initial[3],s.coords[0])
            trial[i]=shoulder(s,length,length*.12)
        assert all(a.coords[j]==b.coords[j] for a,b in zip(trial,base) for j in (0,-1))
        test=inspect(fx,row['path'],trial)
        previous=geometry_metrics([s])
        revised=geometry_metrics([trial[i]])
        if revised['longest_run_mm']['5']>=previous['longest_run_mm']['5']:
            test['errors'].append(('P09','no improvement'))
        if test['stats']['added_length_mm']>=geometry_metrics(fx[5])['added_length_mm']:
            test['errors'].append(('P09','net length'))
        print(i,test['errors'],revised,test['angle'])
        log.append(dict(index=i,result=test))
        if not test['errors']:
            row,lines=test,trial
        assert monotonic()-start<20
    (HERE/'curved.json').write_text(json.dumps(dict(log=log,selected=row),indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    run()
