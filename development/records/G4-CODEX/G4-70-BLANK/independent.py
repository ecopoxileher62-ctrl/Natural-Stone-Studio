"""Replay the same new component outputs against different old plans."""
from bridge import *
a,b=[json.loads((root/f"bridge-{k}.json").read_bytes()) for k in (43,44)]
assert a["seams"]!=b["seams"] and a["faces"][0]==b["faces"][0]
v=json.loads((root/"room-45/layout.json").read_bytes())
outputs=[v,moved(v)]
left,right=[assemble(s,outputs,45) for s in (a,b)]
for key in ("faces","seams","joint_slots","joint_widths_mm","grade_distribution"):
    assert left[key]==right[key],key
print("identical generated faces, seams, widths, grades with different old partitions")
for s in (a,b):
    audit_joints(s)
    assert all(x.equals_exact(y,0) for x,y in zip(domains(a)[2],domains(s)[2]))
assert left["faces"][0]==a["faces"][0]
print("same empty domains, identical locked stone")
a["locked_stones"]=[f["number"] for f in a["faces"]]
before=json.dumps(a)
try:
    planar.edit_stone(a,a["locked_stones"][0],"blank",1,None)
except ValueError as e:
    print(e)
    assert "全部锁定" in str(e)
else:
    raise AssertionError("all locked")
assert json.dumps(a)==before
