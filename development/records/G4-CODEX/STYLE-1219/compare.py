"""Audit real workbench output. Run from repo root, optionally pass NJ run folder."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from shapely.geometry import Polygon

here = Path(__file__).resolve().parent
repo = here.parents[3]
def load(path):
    return json.loads(path.read_bytes())

def metrics(a):
    a = np.asarray(a)/1e6
    return dict(count=len(a), cv=float(a.std()/a.mean()),
                m2_p05_p50_p95=np.percentile(a, [5, 50, 95]).tolist())

def measure(path, key, sha):
    run, = path.glob("runs/*/1")
    layout = load(run/"layout.json")
    report = load(run/"actual/report.json")
    result = load(path/"result.json")
    assert result["success"] and report["local_pass"] and report["native_unchanged"]
    assert layout["request"]["reference"] == sha and layout["request"]["style"] == key
    assert report["cad_faces"] == result["export"]["faces"] == len(layout["faces"])
    assert len(set(f["number"] for f in layout["faces"])) == len(layout["faces"])
    assert report["junctions"]["ok"] and not report["violations"]
    return dict(**metrics([Polygon(f["ring"]).area for f in layout["faces"]]),
                seed=layout.get("effective_seed", layout["request"]["seed"]),
                deviations=len(layout["deviations"]), seconds=result["click_to_render"],
                native_unchanged=True, cad_delta_mm2=report["cad_delta_mm2"],
                dxf_sha256=hashlib.sha256((path/"plan.dxf").read_bytes()).hexdigest())

manifest = repo/"references/originals/MANIFEST.json"
rows = {}
lines = ["# 五风格实测对照", "", "每行均使用独立登记原图。中列是 G0 小样，右列是 120㎡ 完整铺装，缩放比例不同。点击图片查看原尺寸。", "",
         "| 风格 | 用户原图 | G0 | Windows 120㎡ | 工作台与 DXF |", "|---|---|---|---|---|"]
for ref in load(manifest)["images"]:
    key = ref["style_id"]
    sha = ref["sha256"]
    assert hashlib.sha256((manifest.parent/ref["package_path"]).read_bytes()).hexdigest() == sha
    sample = here.parents[1]/"G0-CLOSURE/five-styles"/key
    path = here / dict(A="packed/A",B="final/B",C="C",D="fix/D",E="fix/E")[key]
    data = dict(reference_sha256=sha, G0=metrics([s["area_mm2"] for s in load(sample/"report.json")["stones"]]),
                desktop=measure(path,key,sha))
    if len(sys.argv)>1:
        data["nanjing_9"] = measure(Path(sys.argv[1])/(key+"2" if key in "AE" else key),key,sha)
    rows[key] = data
    print(key,*(round(data[k]["cv"],3) for k in data if k!="reference_sha256"))
    new = next(path.glob("runs/*/1/actual/sample.png")).relative_to(here).as_posix()
    base = path.relative_to(here).as_posix()
    lines.append(f'| {key} | ![原图](../../../../references/originals/{ref["package_path"]}) | ![G0](../../G0-CLOSURE/five-styles/{key}/sample.png) | ![实测]({new}) | [截图]({base}/workspace.png) · [试用 DXF]({base}/plan.dxf) |')
(here/"comparison.json").write_text(json.dumps(rows,indent=2),encoding="utf8")
(here/"COMPARE.md").write_text("\n".join(lines)+"\n",encoding="utf8")

