from pathlib import Path
import json
root=Path(__file__).resolve().parent
d=root.parent/'G4-47-NJ'/'full/25'
data=json.loads((d/'actual/geometry.json').read_bytes())
edges=data['edges']
grades={f['id']:f['grade'] for f in json.loads((d/'layout.json').read_bytes())['faces']}
if __name__=='__main__':
 for i,e in enumerate(edges):
    if len(e['owners'])!=2: continue
    a,b=e['owners']
    if grades[a]+grades[b]!='SS':continue
    print(i,a,b,[(n,[round(x) for x in e['points'][-side]],[(s[0],round(s[1],2),round(s[2],2)) for x in edges if n in x['nodes'] and (s:=x.get('source_interval'))]) for side,n in enumerate(e['nodes'])])
