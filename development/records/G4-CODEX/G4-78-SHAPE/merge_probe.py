from pathlib import Path
import json,sys
from collections import defaultdict,Counter
from itertools import combinations
from board_edit import edit,segment
from selection_geometry import handles,dist
from shapely import Polygon,union_all
base=Path(__file__).resolve().parent
layout=json.loads((base.parent/"G4-70-BLANK/bridge-43.json").read_bytes())
if len(sys.argv)>1:
    layout=json.loads(Path(sys.argv[1]).read_bytes())
owners=defaultdict(set)
faces={f["number"]:f for f in layout["faces"]}
for n,f in faces.items():
    for a,b in zip(f["ring"],f["ring"][1:]):
        owners[segment(a,b)].add(n)
pairs=[owners[segment(*l[:2])] for l in layout["seams"]]
locks=set(layout.get("locked_stones",[]))
available=set(faces)-locks
results={}
def trial(mode,names,pt=(0,0),end=(1,1)):
    spec=dict(mode=mode,number=min(names),amount=1,click=dict(selected=sorted(names),start=pt,end=end))
    try:
        out=edit(layout,**spec)
    except ValueError as e:
        errors[str(e)]+=1
        return False
    print(spec)
    results[mode]=spec
    return True
from stone_limit_worker import LIVE
sys.path.insert(0,str(LIVE))
import curve_trial,ring_edges
for mode in ():
    errors=Counter()
    controls=handles(layout,available,mode)
    print(mode,len(controls))
    for pt,info in controls.items():
        names=pairs[info[0]]
        if mode=="seams":
            other=next((pairs[i] for i,j in controls.values() if pairs[i]!=names and pairs[i]&names),None)
            if not other:continue
            names=names|other
        end=[pt[0]+1,pt[1]+1]
        if mode=="rim":
            end=[q+.03*(r-q) for q,r in zip(pt,info[1])]
        if trial(mode,names,pt,end):break
        if sum(errors.values())>24:break
    print(errors.most_common(3))
for count in (3,2):
    errors=Counter()
    options={tuple(sorted(a|c)) for a in pairs for c in pairs if a&c and len(a|c)==count and a|c<=available}
    polys={n:Polygon(f["ring"]) for n,f in faces.items()}
    for names in sorted(options,key=lambda ns:sum(polys[n].area for n in ns)):
        poly=union_all([polys[n] for n in names])
        if poly.area>layout["request"]["size"][0]*layout["request"]["size"][1]:break
        if poly.geom_type!="Polygon" or poly.interiors:continue
        from ring_edges import count as sides
        if not 5<=sides(poly)<=8:continue
        if trial("combine",names):
            results["merge"+str(count)]=results.pop("combine")
            break
    print(count,len(options),errors.most_common(4))
(base/"merges.json").write_text(json.dumps(results))
