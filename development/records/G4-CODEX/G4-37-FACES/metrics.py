from pathlib import Path
import json,time
import curve_trial,shared_seam_runtime as runtime,planar_speed
root=Path(__file__).resolve().parent
edges,style,*_=json.loads((root.parent/'G4-32-PERF/baseline/input.json').read_bytes())
q=runtime.seam_quality
rules=runtime.thresholds(style)
points=[e['points'] for e in edges if len(e['owners'])==2]
def run():
    t=time.perf_counter()
    result=[q.seam_metrics(p,rules,style) for p in points]
    print(len(result),time.perf_counter()-t)
    return result
planar_speed.install_seam_math()
actual=run()
assert actual==run()
actual[0]['failures'].append('mutation')
assert run()[0]!=actual[0]
actual[0]['failures'].pop()
# Same array identity with an edited coordinate, style and threshold changes.
import numpy as np
def probes():
    x=np.array(points[0])
    cases=[q.seam_metrics(x,rules,style)]
    x[1,0]+=0.00001
    cases.append(q.seam_metrics(x,rules,style))
    cases.append(q.seam_metrics(x,dict(rules,min_bow_ratio=1.0),style))
    cases.append(q.seam_metrics(x,rules,None))
    for y in ([[0,0]],[[0,0],[0,0],[1,1]],[[0,0],[2,1],[3,4],[8,2]]):
        cases.append(q.seam_metrics(y,rules,style))
    return cases
checks=probes()
import importlib
importlib.reload(q)
expected=run()
assert expected==actual and checks==probes()
print('all fields exact')
