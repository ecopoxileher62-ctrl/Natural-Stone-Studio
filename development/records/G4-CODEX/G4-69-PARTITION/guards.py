import json
from pathlib import Path
from nss_app.services import planar
from paving_controls import audit_joints
root=Path(__file__).parent
d=json.loads((root/"partition-layout.json").read_bytes())
audit_joints(d)
d["locked_stones"]=[f["number"] for f in d["faces"]]
before=json.dumps(d)
try:
    planar.edit_stone(d,d["locked_stones"][0],"partition",1,None)
except ValueError as e:
    assert "全部锁定" in str(e)
    print(e)
else:
    raise AssertionError("all locked")
assert json.dumps(d)==before
for field in ("joint_slots","joint_widths_mm"):
    v=json.loads(before)
    v[field][0]=v[field][1] if field=="joint_slots" else 99
    try:
        audit_joints(v)
    except ValueError as e:
        print(field,e)
    else:
        raise AssertionError(field)
