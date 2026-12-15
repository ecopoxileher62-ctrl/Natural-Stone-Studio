"""Apply the continuous 1200x600 stock envelope to archived frozen A/B NPZ.

This is read-only and never generates new stones. Result is NOT construction approval.
"""
import argparse
import io
import json
import sys
import tempfile
import zipfile
from pathlib import Path
import numpy as np
from stock_fit_continuous import exact_stock_fit

def check_archive(archive):
    report={}
    with zipfile.ZipFile(archive) as z,tempfile.TemporaryDirectory() as d:
        if z.testzip() is not None:raise RuntimeError("Archive CRC invalid")
        root=Path(d)
        for name in z.namelist():
            if name.startswith("frozen/") and name.endswith(".py"):
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(name))
        sys.path.insert(0,str(root/"frozen"))
        try:
            from detail_stone_review import graph,faces
            for style in ("A","B"):
                with np.load(io.BytesIO(z.read(f"frozen/{style}-seams.npz")),allow_pickle=False) as f:
                    seams=[f[k] for k in f.files]
                rows=[]
                for index,(_,coords,area) in enumerate(faces(graph(seams))):
                    fit=exact_stock_fit(coords)
                    rows.append({
                        "index":index,"area_mm2":round(float(area),6),
                        "area_exceeds_stock":bool(area>720000+1e-7),
                        "fits_continuous_rotation":fit.fits,
                        "best_margin_violation_mm":round(fit.best_violation,6),
                        "angle_degrees":round(fit.best_rotation_degrees,7),
                        "bounding_width_mm":round(fit.bounding_width,6),
                        "bounding_height_mm":round(fit.bounding_height,6),
                    })
                report[style]={
                    "stones":len(rows),"seams":len(seams),
                    "stock_mm":[1200,600],
                    "pass":sum(r["fits_continuous_rotation"] for r in rows),
                    "fail":sum(not r["fits_continuous_rotation"] for r in rows),
                    "certain_area_exceed":sum(r["area_exceeds_stock"] for r in rows),
                    "faces":rows,
                    "status":"STOCK_ENVELOPE_ONLY_NOT_CONSTRUCTION_APPROVED",
                }
        finally:
            sys.path.pop(0)
            for name in ("detail_stone_review","detail_stone_geometry"):
                sys.modules.pop(name,None)
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive",type=Path)
    p.add_argument("--output",type=Path)
    args=p.parse_args()
    result=check_archive(args.archive)
    print(json.dumps({k:{a:b for a,b in v.items() if a!="faces"} for k,v in result.items()},indent=2))
    if args.output:args.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
