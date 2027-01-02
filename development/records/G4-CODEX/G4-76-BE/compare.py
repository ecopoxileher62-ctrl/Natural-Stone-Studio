"""Locate the screenshot arrow by normalized CAD extent, not a fixed edge id."""
from pathlib import Path
import numpy as np,json
from board_clearance import reverses
root=Path(__file__).resolve().parent
for name in ("oldB45","runB45","runB44","runE44"):
    d=json.loads((root/name/"layout.json").read_bytes())
    pts=np.vstack([q["ring"] for q in d["faces"]])
    a=pts.min(axis=0)
    target=a+(pts.max(axis=0)-a)*[(416-216)/(1024-216),(778-451)/(778-42)]
    nearest=min((np.linalg.norm(np.array(s)-target,axis=1).min(),i) for i,s in enumerate(d["seams"]))
    seam=d["seams"][nearest[1]]
    turns=np.diff(np.unwrap(np.arctan2(*np.diff(seam,axis=0).T[::-1])))*180/np.pi
    print(name,"nearest sample mm",round(nearest[0],2),"index",nearest[1],"turn excess deg",round(abs(turns).sum()-abs(turns.sum()),1),"reversal",bool(reverses(seam)),"all",sum(bool(reverses(s)) for s in d["seams"]))
