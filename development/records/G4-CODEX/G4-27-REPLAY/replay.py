"""Follow the seven owner pairs through desktop coordination."""
from pathlib import Path
import json
import numpy as np
import curve_trial
from shared_seam_runtime import thresholds, seam_quality

folder = Path(__file__).resolve().parent
prior = folder.parent / "G4-26-LOCAL-RING"
pairs = json.loads((prior / "final-conflict-comparison.json").read_bytes())["new"]
old = folder.parent / "G4-24-INTERLEAVE/B1200-interleave"
stages = {}
for label, directory, name in (
    ("old_first",old,"joint-first.json"), ("old_final",old,"geometry.json"),
    ("local_final",prior,"geometry.json"), ("selection",folder,"selection.json"),
    ("coordinated",folder,"coordinated.json"), ("settled",folder,"settled.json"),
    ("donors",folder/"B1200-neighbours","geometry.json"), ("new_final",folder/"B1200-compound","geometry.json")
):
    path = next(directory.rglob(name), None)
    if path is None:
        continue
    data = json.loads(path.read_bytes())
    edges = data["edges"] if isinstance(data,dict) else data
    stages[label] = {tuple(sorted(e["owners"])):e for e in edges if len(e["owners"])==2}

rules = thresholds("B")
report = {}
for pair in pairs:
    key = tuple(pair)
    entries = {}
    for label, edges in stages.items():
        e = edges[key]
        pts = np.asarray(e["points"])
        stats = seam_quality.seam_metrics(pts,rules,"B")
        entries[label] = dict(nodes=e["nodes"], ends=pts[[0,-1]].tolist(),
                              failures=stats["failures"], bow=stats["bow"]["bow_ratio"],
                              straight=stats["straight_run"]["length_mm"])
    report[str(pair)] = entries
    print(pair, " ".join(f"{label}={','.join(row['failures']) or 'pass'}" for label,row in entries.items()))
if "settled" in stages:
    print("same seven before new search:", all(stages["local_final"][tuple(pair)]["points"] ==
          stages["settled"][tuple(pair)]["points"] for pair in pairs))
(folder / "seven.json").write_text(json.dumps(report,indent=2), encoding="utf8")
