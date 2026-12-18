"""Real DXFs stay local. Publish aggregate verification without site coordinates."""
import hashlib, json, os, subprocess, sys, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from nss_app.services import planar

src, folder = map(lambda s:Path(s).resolve(), sys.argv[1:3])
folder.mkdir(exist_ok=True)
style,seed=sys.argv[3],int(sys.argv[4])
raw = planar.calculation_view(src.read_bytes(), True)
regions = planar.inspect(raw)
from multi_outer_source import build_region_native_view
ref = planar.references()[style][1]
started = time.monotonic()
sha = lambda data:hashlib.sha256(data).hexdigest()

def run(item):
    i,region = item
    out = folder/str(i)
    out.mkdir(exist_ok=True)
    area = region["outer_area_mm2"]-region["hole_area_mm2"]
    request = dict(version="planar-v1",region=i,seed=seed,joint_mm=0,reference=ref,
                   style=style,size=[1800.,1200.],area=area,layout="reference")
    src_view = build_region_native_view(raw,region["entity_handles"])
    (out/"source.dxf").write_bytes(src_view)
    (out/"request.json").write_text(json.dumps(request))
    t = time.monotonic()
    with (out/"worker.log").open("wb") as log:
        result = subprocess.run([sys.executable,str(planar.engine_path()/"planar_worker.py"),str(out)],
                                stdout=log,stderr=subprocess.STDOUT)
    row = dict(region=i,area_mm2=area,seconds=time.monotonic()-t,code=result.returncode)
    if not result.returncode:
        data=(out/"layout.json").read_bytes()
        layout=json.loads(data)
        row.update(faces=len(layout["faces"]),deviations=len(layout["deviations"]),layout_sha256=sha(data))
    (out/"summary.json").write_text(json.dumps(row))
    print(row,flush=True)
    return row

with ThreadPoolExecutor(max_workers=2) as pool:
    rows=list(pool.map(run,enumerate(regions,1)))
report=dict(source_sha256=sha(src.read_bytes()),style=style,seed=seed,regions=rows,
            elapsed=time.monotonic()-started)
try:
    if all(not r["code"] for r in rows):
        layouts=[json.loads((folder/str(i+1)/"layout.json").read_bytes()) for i in range(len(rows))]
        report["export"]=planar.export_plan(raw,layouts,folder/"plan.dxf")
        report["dxf_sha256"]=sha((folder/"plan.dxf").read_bytes())
finally:
    (folder/"summary.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
