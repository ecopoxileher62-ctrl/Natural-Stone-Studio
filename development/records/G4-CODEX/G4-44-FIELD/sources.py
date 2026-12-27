from pathlib import Path
import json,hashlib,ezdxf
from nss_app.services import planar as p
from collections import Counter
root=Path(__file__).resolve().parent
for path in root.glob('*碎拼.dxf'):
 raw=p.calculation_view(path.read_bytes(),True)
 print(path.name,hashlib.sha256(path.read_bytes()).hexdigest(),Counter(e.dxftype() for e in ezdxf.readfile(path).modelspace()))
 print([(round((r['outer_area_mm2']-r['hole_area_mm2'])/1e6,2),len(r['paths'])-1) for r in p.inspect(raw)])
for k,(path,d) in p.references().items():
 m=p.measure_linework(path,d)
 print(k,m['complete'],m['chord_samples'])
