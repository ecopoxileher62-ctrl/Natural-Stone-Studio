from seam_quality import audit_dxf, load_thresholds
from pathlib import Path
import json,ezdxf
t=load_thresholds("thresholds.json")
for glob in ["G2-WORKBUDDY/G2-120M2-BASE*/construction.dxf","G3-WORKBUDDY/G2-27-M*/batch/combined-network.dxf"]:
    path=next(Path('..').glob(glob))
    d=audit_dxf(path,{**t["shared"],**t["styles"]["A"]},"A")
    seams=list(ezdxf.readfile(path).modelspace().query('LWPOLYLINE[layer=="OF-填充"]'))
    stats={k:v for k,v in d.items() if k not in ["offenders","seam_records"]}
    stats["first_offender_by_type"]={}
    for i,r in enumerate(d["seam_records"]):
        for err in r["failures"]:
            stats["first_offender_by_type"].setdefault(err, [i,seams[i].dxf.handle, list(seams[i].get_points("xy")[0])])
    print(json.dumps(stats,ensure_ascii=False))
