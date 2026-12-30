from pathlib import Path
import json,sys,subprocess,shutil
root=Path(__file__).resolve().parent
old=root.parent/"G4-70-BLANK"
name=sys.argv[1]
src=old/("C-44-0" if name.startswith("C") else "room-44")
dst=root/name
dst.mkdir(exist_ok=True)
shutil.copyfile(src/"source.dxf",dst/"source.dxf")
req=json.loads((src/"request.json").read_bytes())
req.update(seed=44,blank_variant=0 if name=="C" else 1)
(dst/"request.json").write_text(json.dumps(req))
subprocess.run([sys.executable,"research/g2_chatgpt/planar_worker.py",str(dst)],check=True)


