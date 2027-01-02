from pathlib import Path
import json,traceback
from concurrent.futures import ThreadPoolExecutor
from nss_app.services import planar
root=Path(__file__).resolve().parent
planar.engine_path()
def run(name):
    raw=planar.calculation_view((root.parent/"G4-54-CONTOURS"/(name+".dxf")).read_bytes())
    folder=root/name
    try:
        layout=folder/"1/layout.json"
        if not layout.exists():
            planar.generate(raw,{"all":dict(style="A",size=[1800,1200],layout="reference")},folder,43,lambda x:None)
        items=[json.loads(layout.read_bytes())]
        report=planar.export_plan(raw,items,root/(name+".dxf"))
        (root/(name+".json")).write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf8")
        print(name,report,flush=True)
    except Exception:
        (root/(name+"-error.txt")).write_text(traceback.format_exc(),encoding="utf8")
        print(name,traceback.format_exc()[-350:],flush=True)
with ThreadPoolExecutor(max_workers=2) as pool:
    list(pool.map(run,["legacy","bulge","concave","ellipse"]))
