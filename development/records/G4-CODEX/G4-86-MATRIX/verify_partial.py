"""Replay both persisted runs independently of the in-memory comparison."""
from matrix import root, planar, json
folder=root/"partial"
raw=(folder/"pair.dxf").read_bytes()
first=[json.loads(p.read_bytes()) for p in sorted(folder.glob("both/*/layout.json"))]
local,=folder.glob("local/*/layout.json")
index=int(local.parent.name)
second=[json.loads(local.read_bytes()) if row["request"]["region"]==index else row for row in first]
assert len(first)==2 and first[index-1]["faces"]!=second[index-1]["faces"]
audit={}
for name, rows in [("original", first), ("combined", second)]:
    audit[name]=planar.export_plan(raw,rows,folder/(name+".dxf"))
(folder/"readback.json").write_text(json.dumps(audit,indent=2))
