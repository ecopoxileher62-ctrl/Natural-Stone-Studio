import json
from pathlib import Path
from shapely.geometry import LineString
import curve_trial, junctions, planar_joint

root=Path(__file__).resolve().parent.parent/'G4-35-REUSE/final/C1800/1'
unit=json.loads((root/'scale-plan.json').read_bytes())['unit_mm']
edges=json.loads((root/'actual/geometry.json').read_bytes())['edges']
original=[LineString(e['points']) for e in edges]
gate=planar_joint._junction_gate(unit)
outcomes=[]
def check(lines):
    expected=junctions.audit(lines,unit)['ok']
    assert gate(lines)==expected
    outcomes.append(expected)
check(original)
for i,e in enumerate(edges):
    if len(e['owners'])!=2:
        continue
    a,b=e['points'][0],e['points'][-1]
    for points in ([a,b],[a,a,b],[a,[6000,5000],b],[b,a],[a,[0,0]]):
        lines=original.copy()
        lines[i]=LineString(points)
        check(lines)
    check(original)
    if len(outcomes)>24:
        break
assert True in outcomes and False in outcomes
print('junction verdicts exact',len(outcomes),outcomes.count(True),'passed',outcomes.count(False),'rejected')
