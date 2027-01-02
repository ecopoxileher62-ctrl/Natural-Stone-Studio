from pathlib import Path
import sys,json
import numpy as np
from shapely.geometry import Polygon
from shapely import STRtree
root=Path(__file__).resolve().parent
profiles=json.loads((root.parents[1]/"G0-FIVE-JUNCTIONS/profiles.json").read_bytes())
def measure(file):
    item=json.loads(file.read_bytes())
    req=item["request"]
    s=req["style"]
    assert req["reference"]==profiles[s]["sha256"]
    polys=[Polygon(f["ring"]) for f in item["faces"]]
    a=np.array([p.area for p in polys])
    tree=STRtree(polys)
    contacts=[(i,j) for i,p in enumerate(polys) for j in tree.query(p) if i>j and p.boundary.intersection(polys[j].boundary).length>1e-5]
    i,j=np.array(contacts).T
    ratio=np.maximum(a[i],a[j])/np.minimum(a[i],a[j])
    small=np.maximum(a[i],a[j])<=np.quantile(a,.2)
    return dict(n=len(a),median=round(float(np.median(ratio)),4),ref=round(profiles[s]["median_adjacent_ratio"],4),
                small_pair=round(float(small.mean()),4),equal20=round(float(np.mean(ratio<=1.2)),4),
                cv=round(float(a.std()/a.mean()),4),gap=round(item["scale"]["remaining_mm"],2),
                grade=item["grade_distribution"]["passed"],shares=item["grade_distribution"]["area_share"],
                deviations=len(item["deviations"]),seed=item.get("effective_seed",req["seed"]),area=req["area"])
if __name__=="__main__":
    result={}
    for file in sorted(root.glob("*/*/*/layout.json"))+list((root.parent/"G4-60-SCALE/final").glob("*/standard/8/layout.json")):
        row=measure(file)
        key=str(file.relative_to(root.parent))
        result[key]=row
        print(file.parents[2].name,file.parents[1].name,*list(row.values())[:9],row["deviations"])
    (root/"measured.json").write_text(json.dumps(result,indent=2))
