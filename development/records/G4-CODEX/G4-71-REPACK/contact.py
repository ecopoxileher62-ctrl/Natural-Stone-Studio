from pathlib import Path
import sys,json
root=Path(__file__).parent
sys.path.insert(0,str(root.parent/"G4-70-BLANK"))
from generate import sample
import blank_partition as bp
src=sample("R1-Mw04")
v=json.loads((root.parent/"G4-70-BLANK/probe/layout.json").read_bytes())
def pick(end,choices,unit):
    pts=sorted(choices,key=lambda p:(bp.math.dist(end,p),p))
    return pts[rank] if bp.math.dist(end,pts[0])>unit*.2 else pts[0]
bp.select_contact=pick
for rank in range(1,10):
    try:
        d=bp.assemble(src,[v],44)
        print("ok",rank)
        break
    except ValueError as e:print(rank,str(e)[:130])
