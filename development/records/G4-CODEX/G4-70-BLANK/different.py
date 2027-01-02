from bridge import *
from board_edit import edit
a=json.loads((root/"bridge-43.json").read_bytes())
alternate=json.loads((root.parent/"G4-69-PARTITION/split-layout.json").read_bytes())
original=sample("R1-Mw04")
b=assemble(a,[original,moved(alternate)],43)
assert [p.normalize().wkb for p in domains(a)[2]]==[p.normalize().wkb for p in domains(b)[2]]
assert len(b["faces"])!=len(a["faces"])
assert a["faces"][0] in b["faces"]
print("different old counts",len(a["faces"]),len(b["faces"]))
(root/"split-old.json").write_text(json.dumps(b))
v=json.loads((root/"room-44/layout.json").read_bytes())
left,right=[assemble(src,[v,moved(v)],44) for src in (a,b)]
for k in ("faces","seams","joint_widths_mm","grade_distribution"):
    assert left[k]==right[k],k
print("identical new geometry, widths and grade",len(right["faces"]))

