from pathlib import Path
import sys,json
root=Path(__file__).parent
sys.path.insert(0,str(root.parent/"G4-70-BLANK"))
from generate import sample
import blank_partition as bp
from shapely.geometry import Point,Polygon
from shapely.ops import polygonize_full
src=sample("C")
v=json.loads((root/"Cslide/layout.json").read_bytes())
def trace(frame,event,arg):
    if event=="exception" and frame.f_code==bp.build.__code__:
        z=frame.f_locals
        from ring_edges import count
        for cell in z["cells"].geoms:
            if z["unlocked"].contains(cell.representative_point()) and min(cell.distance(Polygon(src["faces"][i]["ring"])) for i in (3,95))<1:
                s=z["regions"].stone([bp.LineString(cell.exterior.coords)])
                if s["hard"]: print(str(__import__("field_limits").GRADER.classify("sample",cell))[-580:])
                print([round(v) for v in cell.bounds],s["hard"],count(cell),s["measure"].effective_edge_count)
        for i in [i for i,line in enumerate(z["fresh"]) if line!=v["seams"][i]]:
            print(i,[round(bp.math.dist(z["fresh"][i][k],v["seams"][i][k]),2) for k in (0,-1)])
    return trace
sys.settrace(trace)
bp.build(src,[v],44)

