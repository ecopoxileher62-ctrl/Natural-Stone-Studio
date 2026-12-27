from field import *
import curve_trial as c, numpy as np,arc_sites,inspect
def trace(f,event,arg):
 if event=='return' and f.f_code.co_name=='scaffold':
    print(f.f_lineno,inspect.getsourcelines(arc_sites.scaffold)[0][f.f_lineno-arc_sites.scaffold.__code__.co_firstlineno].strip())
 return trace if f.f_code.co_name=='scaffold' else None
for i,n in [(3,35),(14,23)]:
 a,_=c.outline(c.collect(c.ezdxf.readfile(root/'南京'/str(i)/'source.dxf').modelspace()))
 a=c.translate(a,*-np.array(a.bounds[:2]))
 print(i,[round(r.length) for r in arc_sites.convex_spans(a)])
 print(arc_sites.taper_sites(a,np.sqrt(a.area/n)))
 sys.settrace(trace)
 arc_sites.scaffold(a,n,43)
 sys.settrace(None)

