from metrics import root,metrics
from nss_app.services import planar
import json
samples=root.parent/"G4-54-CONTOURS"
for name in ("segments","arc"):
    raw=planar.calculation_view((samples/(name+".dxf")).read_bytes())
    old=samples/name/"1/layout.json"
    request=json.loads(old.read_bytes())["request"]
    config={key:request[key] for key in ("style","size","layout")}
    folder=root/name
    planar.generate(raw,{"all":config},folder,request["seed"],lambda msg:None)
    new=folder/"1/layout.json"
    print(name,metrics(old),metrics(new))
    report=planar.export_plan(raw,[json.loads(new.read_bytes())],folder/"plan.dxf")
    (folder/"readback.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(report["regions"])
