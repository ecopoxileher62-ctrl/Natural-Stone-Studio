import hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parent
for before,after in [("base","after"),("fixed","faster"),("faster","final")]:
    times=[]
    layouts=[]
    for name in (before,after):
        folder=root/name
        layout=json.loads((folder/"1/layout.json").read_bytes())
        layouts.append(layout)
        result=json.loads((folder/"result.json").read_bytes())
        times.append(result["seconds"])
        for key in ("equal","variable","first","second"):
            for r in result.get(key,[]):
                assert r["closure_error_mm2"]==r["coverage_error_mm2"]==0
        print(name,times[-1],hashlib.sha256(json.dumps(layout,sort_keys=True).encode()).hexdigest())
    assert layouts[0]==layouts[1]
    print("identical layout, elapsed reduction %",100*(1-times[1]/times[0]))
