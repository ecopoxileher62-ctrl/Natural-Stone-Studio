from pathlib import Path
import numpy as np,json,sys
from shapely.geometry import Polygon
root=Path(__file__).resolve().parent
def dist(a):
 a=np.array(a)
 x=a/a.mean()
 return dict(count=len(a),cv=round(float(x.std()),5),small_medium_large=np.histogram(x,[0,.75,1.25,np.inf])[0].tolist(),p10_p50_p90=np.round(np.quantile(a,[.1,.5,.9])/1.e6,5).tolist())
def measure(path):
 layout=json.loads(next(path.rglob('layout.json')).read_bytes())
 return dict(**dist([Polygon(f['ring']).area for f in layout['faces']]),deviations=len(layout['deviations']),seed=layout.get('effective_seed',layout['request']['seed']))
data={}
for k,folder in zip("ACDE",['packed/A','C','fix/D','fix/E']):
 if not list((root/'final'/k).rglob("layout.json")): continue
 source=root.parents[1]/"G0-CLOSURE/five-styles"/k/"report.json"
 data[k]=dict(g0=dist([f['area_mm2'] for f in json.loads(source.read_bytes())['stones']]),before=measure(root.parent/'STYLE-1219'/folder),after=measure(root/'final'/k))
 print(k,[(q['cv'],q['small_medium_large']) for q in data[k].values()])
(root/'final-distribution.json').write_text(json.dumps(data,indent=2))

