"""Compare actual geometry with G4-86, not just the grade labels."""
import json
from pathlib import Path
root = Path(__file__).resolve().parent
def read(p):
    return json.loads(p.read_bytes())

def record(base, i):
    folder = base/"runs"/str(i)
    data = read(folder/"1/layout.json")
    audit, = read(folder/"audit.json")["regions"]
    return data, dict(share=data["grade_distribution"]["area_share"],
                      passed=data["grade_distribution"]["passed"],
                      deviations=len(data["deviations"]), **audit)

old = root.parent/"G4-86-MATRIX"
results=[]
for i in range(15):
    before, base = record(old, i)
    now, current = record(root, i)
    assert before["request"] == now["request"]
    same = all(before[key] == now[key] for key in ("faces","wall_spans","seams","origin"))
    results.append(dict(case=i, style=now["request"]["style"], geometry_equal=same,
                        previous=base, current=current))
    print(i, same, current["passed"], base["deviations"], current["deviations"])
(root/"comparison.json").write_text(json.dumps(results,indent=2))
