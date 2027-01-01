from pathlib import Path
import json, ast
root=Path(__file__).resolve().parent
for key in ("Cref","C","C2","Eref","E","E2"):
    path=(root.parent/"G4-99-MEASURE" if key.endswith("ref") else root)/key
    phases=(path/"1/phases.log").read_text(encoding="utf-8").splitlines()
    intervals=[]
    for line in phases:
        stamp,label=line.split(" ",1)
        if label=="共享缝校核":
            start=float(stamp)
        if label.startswith("共享缝校核（") and label.endswith(("/387）","/654）")):
            if start is not None and label in ("共享缝校核（387/387）","共享缝校核（654/654）"):
                intervals.append(round(float(stamp)-start,4))
                start=None
    assert len(intervals)==2
    rows=[ast.literal_eval(line[11:]) for line in (path/"1/worker.log").read_text(encoding="utf8",errors="replace").splitlines() if line.startswith("prediction ")]
    print(key, "generate", round(json.loads((path/"result.json").read_bytes())["seconds"],3),
          "coordinate", intervals,round(sum(intervals),3),
          {k:round(sum(row.get(k,0) for row in rows),3) for k in ("front_wait","pending_wait","reselect_seconds")})
