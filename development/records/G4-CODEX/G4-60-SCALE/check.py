from pathlib import Path
from nss_app.services import planar
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor
import json,traceback,sys
root=Path(__file__).resolve().parent
raw=planar.calculation_view((root.parent/"G4-48-NJ"/"南京大区碎拼.dxf").read_bytes(),True)
planar.engine_path()
from paving_controls import audit_joints
refs=planar.references()
cases=dict(standard={})
def test(pair):
    style,name=pair
    path=root/'final'/style/name
    image,digest=refs[style]
    config=dict(style=style,size=[1800,1200],layout="reference",**cases[name])
    if name=="custom":
        config["custom_sha"]=digest
    try:
        file=path/"8/layout.json"
        if not file.exists():
            planar.generate(raw,{"all":config},path,43,lambda msg:None,region_ids=(8,),images={digest:image.read_bytes()})
        item=json.loads(file.read_bytes())
        req=item["request"]
        assert req["reference"]==digest and req["style"]==style and planar.design_controls(req)==planar.design_controls(config)
        audit_joints(item)
        row=dict(seed=item.get("effective_seed",43),count=len(item["faces"]),passed=item["grade_distribution"]["passed"],
                 shares=item["grade_distribution"]["area_share"],deviations=len(item["deviations"]),
                 shape=sha256(json.dumps([f["ring"] for f in item["faces"]]).encode()).hexdigest())
        (path/"verified.json").write_text(json.dumps(row,indent=2))
        print(style,name,row["count"],row["passed"],row["seed"],flush=True)
    except Exception as exc:
        path.mkdir(parents=True,exist_ok=True)
        (path/"error.txt").write_text(traceback.format_exc(),encoding="utf8")
        print(style,name,str(exc),flush=True)
with ThreadPoolExecutor(max_workers=3) as pool:
    list(pool.map(test,[(s,n) for n in cases for s in (sys.argv[1] if len(sys.argv)>1 else "ABCDE")]))
