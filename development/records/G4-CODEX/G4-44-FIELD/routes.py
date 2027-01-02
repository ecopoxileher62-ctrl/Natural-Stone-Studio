from field import *
import curve_trial as c,numpy as np,arc_sites as a
for name in ['宁波','南京']:
 raw=p.calculation_view(next(root.glob(name+'*碎拼.dxf')).read_bytes(),True)
 for i,r in enumerate(p.inspect(raw),1):
    folder=root/name/str(i)
    shape,_=c.outline(c.collect(c.ezdxf.readfile(folder/'source.dxf').modelspace()))
    n=json.loads((folder/'scale-plan.json').read_bytes())['piece_count']
    runs=list(a.curved_runs(shape))
    convex=list(a.convex_spans(shape))
    if runs or a.taper_sites(shape,np.sqrt(shape.area/n)):
        print(name,i,n,a.boundary_capacity(r['paths'],n),len(runs),round(sum(x.length for x in convex)/shape.length,3),bool(a.taper_sites(shape,np.sqrt(shape.area/n))))
