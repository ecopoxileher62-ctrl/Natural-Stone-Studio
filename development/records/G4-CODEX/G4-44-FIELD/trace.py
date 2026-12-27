from field import *
import curve_trial as c, numpy as np,arc_sites,inspect
def trace(f,event,arg):
 if event=='return' and f.f_code.co_name=='scaffold':
    print(f.f_lineno,inspect.getsourcelines(arc_sites.scaffold)[0][f.f_lineno-arc_sites.scaffold.__code__.co_firstlineno].strip())
 return trace if f.f_code.co_name=='scaffold' else None
for i,n in [(3,19),(6,24),(8,17),(14,36)]:
 a,_=c.outline(c.collect(c.ezdxf.readfile(root/'南京'/str(i)/'source.dxf').modelspace()))
 a=c.translate(a,*-np.array(a.bounds[:2]))
 print(i,[round(r.length) for r in arc_sites.convex_spans(a)])
 sys.settrace(trace)
 arc_sites.scaffold(a,n,43)
 sys.settrace(None)
