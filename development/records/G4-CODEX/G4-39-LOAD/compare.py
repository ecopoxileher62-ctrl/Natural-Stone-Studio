from pathlib import Path
import json
root=Path(__file__).resolve().parent
base=root.parent/'G4-38-WAVE/third/C1800'
def read(p):
    return json.loads(p.read_bytes())
for case in [base]+[root/name/'C1800' for name in ('before','compact','split','vector','ordered','final','repeat','third')]:
    result=read(case/'result.json')
    print(case.parent.name,result['seconds'],result['total'])
    assert result['source']=='B43.dxf' and result['seed']==43
    for f in ['1/layout.json','1/actual/geometry.json']:
        a,b=[read(c/f) for c in [base,case]]
        if 'geometry' in f:
            a.pop('input_sha256')
            b.pop('input_sha256')
        assert a==b, [k for k in a if a[k]!=b.get(k)]
    print("Exact layout, geometry and selection history")
