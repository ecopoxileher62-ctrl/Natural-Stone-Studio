from pathlib import Path
import json,sys
from board_edit import edit,segment
from nss_app.services import planar
from collections import defaultdict
from shapely.geometry import Polygon
root=Path(__file__).parent
d=json.loads((root.parent/"G4-30-CURVES/regression/single_region_with_hole/1/layout.json").read_bytes())
raw=planar.calculation_view(Path("application/fixtures/single_region_with_hole.dxf").read_bytes(),True)
lock=d["faces"][3]
d["locked_stones"]=[lock["number"]]
def run(mode,f,pt):
    print(mode,f["number"],flush=True)
    try:
        v=edit(d,f["number"],mode,1,pt)
    except ValueError as e:
        print(e)
        return False
    assert lock in v["faces"]
    print(v.get("moved_nodes"),len(v["manual_edits"][-1]["affected"]))
    report=planar.export_plan(raw,[v],root/f"hole-{mode}.dxf")
    print(report)
    assert report["regions"][0]["holes"] and report["regions"][0]["closure_error_mm2"]==0
    (root/f"hole-{mode}.json").write_text(json.dumps(v),encoding="utf8")
    return True
if "partition" in sys.argv:
    run("partition",lock,None)
if "free" in sys.argv:
    for f in d["faces"]:
        if run("free",f,f["center"]):break
if "split" in sys.argv:
    for f in d["faces"]:
        if f["grade"]=="P" and run("split",f,f["center"]):break
if "merge" in sys.argv:
    lookup=defaultdict(list)
    for f in d["faces"]:
        for a,b in zip(f["ring"],f["ring"][1:]):
            lookup[segment(a,b)].append(f)
    for l in d["seams"]:
        a,b=lookup[segment(*l[:2])]
        if a["grade"]=="S" and b["grade"]=="S" and run("merge",a,l[len(l)//2]):break
