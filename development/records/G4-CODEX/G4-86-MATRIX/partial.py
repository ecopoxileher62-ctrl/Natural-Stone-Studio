import hashlib
import json
from matrix import cases, root, planar, ezdxf

folder = root / "partial"
folder.mkdir(exist_ok=True)
doc = ezdxf.new()
doc.units = 4
for name, offset in [("strip", 0), ("concave", 10000)]:
    for ring in cases[name]:
        doc.modelspace().add_lwpolyline([(x+offset,y) for x,y in ring], close=True)
cad = folder / "pair.dxf"
if not cad.exists():
    doc.saveas(cad)
raw = cad.read_bytes()
cfg = {"all":dict(style="C",size=[1800,1200],stone_scale="standard")}
def digest(row):
    return hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()

first = [json.loads(p.read_bytes()) for p in sorted(folder.glob("both/*/layout.json"))]
if not first:
    first = planar.generate(raw,cfg,folder/"both",43,print)
assert len(first)==2
before = {r["request"]["region"]: digest(r) for r in first}
index = min(first,key=lambda row:row["request"]["area"])["request"]["region"]
cfg[str(index)] = dict(style="A",size=[1500,1000],stone_scale="small")
second = planar.generate(raw,cfg,folder/"verified",43,print,region_id=index,previous=first)
after = {r["request"]["region"]:digest(r) for r in second}
assert before.keys()==after.keys() and [i for i in before if before[i]!=after[i]]==[index]
assert next(r for r in first if r["request"]["region"]==index)["faces"] != next(r for r in second if r["request"]["region"]==index)["faces"]
result = dict(index=index, before=before, after=after)
for name,rows in [("beforeCAD",first),("afterCAD",second)]:
    result[name]=planar.export_plan(raw,rows,folder/(name+".dxf"))
    assert len(result[name]["regions"])==2
(folder/"audit.json").write_text(json.dumps(result,indent=2))
