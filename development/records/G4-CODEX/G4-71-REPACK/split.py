from pathlib import Path
import sys,json
root=Path(__file__).parent
sys.path.insert(0,str(root.parent/"G4-70-BLANK"))
from board_edit import edit
from blank_partition import *
from nss_app.services import planar
d=json.loads((root.parent/"G4-70-BLANK/ui-44.json").read_bytes())
for f in d["faces"]:
    if f["grade"]!="P" or "w" not in f["number"]:continue
    print(f["number"],flush=True)
    try:
        b=edit(d,f["number"],"split",1,f["center"])
    except ValueError as e:
        print(e,flush=True)
        continue
    print(len(b["faces"]))
    (root/"reconnected.json").write_text(json.dumps(b))
    break
