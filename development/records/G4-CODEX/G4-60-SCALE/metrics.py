from pathlib import Path
import json, numpy as np
from shapely.geometry import Polygon
root=Path(__file__).resolve().parent
profiles=json.loads((root.parents[1]/"G0-FIVE-JUNCTIONS/profiles.json").read_bytes())
def metrics(file):
    item=json.loads(file.read_bytes())
    s=item['request']['style']
    assert item['request']['reference']==profiles[s]['sha256']
    polys=[Polygon(f['ring']) for f in item['faces']]
    area=np.array([p.area for p in polys])
    pairs=[(i,j) for i,p in enumerate(polys) for j,q in enumerate(polys[:i]) if p.intersection(q).length>1e-5]
    ratios=[max(area[i],area[j])/min(area[i],area[j]) for i,j in pairs]
    d=item['grade_distribution']
    scale=item['scale']
    return dict(stock_gap=round(scale['remaining_mm'],2),peak=round(area.max()/scale['peak_area_mm2'],4),
                cv=round(area.std()/area.mean(),4),median=round(float(np.median(ratios)),4),ref=round(profiles[s]['median_adjacent_ratio'],4),
                pairs=len(pairs),area_error=round(sum(abs(v) for v in d['area_share_delta'].values()),5),
                shares=d['area_share'],passed=d['passed'],deviations=len(item['deviations']),seed=item.get('effective_seed',item['request']['seed']))
if __name__=="__main__":
    for s in "ABCDE":
        for folder in (root.parent/"G4-51-SWITCH",root,root/"ranked",root/"anchor"):
            file=folder/s/"standard/8/layout.json"
            if file.exists():
                d=metrics(file)
                print(s,*[v for k,v in d.items() if k!="shares"])
