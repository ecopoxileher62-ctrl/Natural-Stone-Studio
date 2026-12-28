import json
from pathlib import Path
root=Path(__file__).resolve().parent
for p in sorted(root.rglob("layout.json")):
    data=json.loads(p.read_bytes())
    print(p.relative_to(root),data.get("effective_seed",data["request"]["seed"]),len(data["faces"]),data["grade_distribution"]["passed"],[round(x*100,2) for x in data["grade_distribution"]["area_share"].values()],data["scale"]["envelope_mm"],len(data["deviations"]))
