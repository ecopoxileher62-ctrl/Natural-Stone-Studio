from pathlib import Path
from nss_app.services import planar
from hashlib import sha256
import json
root = Path(__file__).resolve().parent
source = root.parent/"G4-48-NJ"
raw = (source/"南京大区碎拼.dxf").read_bytes()
raw = planar.calculation_view(raw, True)
planar.engine_path()
image, digest = planar.references()["A"]
images = {digest:image.read_bytes()}
base = dict(style="A",size=[1800,1200],layout="reference")
cases = dict(standard={}, small=dict(stone_scale="small"), large=dict(stone_scale="large"),
             ratio=dict(area_mix="more_large"), mixed=dict(placement="mixed"),
             equal=dict(joint_mode="equal",joint_mm=4,joint_max_mm=4),
             variable=dict(joint_mode="variable",joint_mm=2,joint_max_mm=6))
for f in ("close","balanced","free"):
    cases[f] = dict(custom_sha=digest,fidelity=f)
for name, changes in cases.items():
    try:
        path = root/name
        if not (path/"4/layout.json").exists():
            planar.generate(raw, {"all":base|changes}, path, 43, lambda msg:None, region_ids=(4,), images=images)
        from paving_controls import audit_joints
        item = json.loads((path/"4/layout.json").read_bytes())
        audit_joints(item)
        widths = item.get("joint_widths_mm",[0])
        print(name,len(item["faces"]),sha256(json.dumps([f["ring"] for f in item["faces"]]).encode()).hexdigest()[:12],min(widths),max(widths),item.get("joint_area_mm2",0),len(item["deviations"]))
    except Exception as exc:
        print(name,repr(exc))

