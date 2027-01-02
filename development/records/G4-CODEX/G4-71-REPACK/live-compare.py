from pathlib import Path
import json
from shapely.geometry import Polygon
from shapely import STRtree
root=Path(__file__).parent

def topology(layout):
    owners={}
    for f in layout["faces"]:
        for a,b in zip(f["ring"],f["ring"][1:]):
            owners.setdefault(tuple(sorted((tuple(a),tuple(b)))),set()).add(f["id"])
    return {tuple(sorted(ids)) for ids in owners.values() if len(ids)==2}

def compare(a,b):
    cells=[Polygon(f["ring"]) for f in b["faces"]]
    tree=STRtree(cells)
    same=[]
    for f in a["faces"]:
        poly=Polygon(f["ring"])
        if any(poly.equals(cells[i]) for i in tree.query(poly)):
            same.append(f["number"])
    print("request",b["blank_seed"],"effective",b["manual_edits"][-1].get("effective_seeds"),
          "identical outlines",same,"changed owner-id pairs",len(topology(a)^topology(b)),
          "deviations",len(b["deviations"]))
    assert a["faces"][0]==b["faces"][0]
    assert a["seams"]!=b["seams"]

a=json.loads((root.parent/"G4-70-BLANK/bridge-43.json").read_bytes())
for k in [44,45]:
    b=json.loads((root/("live-45.json" if k==45 else "ui-44.json")).read_bytes())
    compare(a,b)
    a=b

