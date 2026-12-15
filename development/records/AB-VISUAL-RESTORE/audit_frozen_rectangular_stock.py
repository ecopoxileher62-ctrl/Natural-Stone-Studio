#!/usr/bin/env python3
"""Read-only preliminary 1200x600 mm cutting-envelope scan on archived frozen A/B.

For every rebuilt face, sample rotations at 0.5-degree intervals and test
axis-aligned bounds at that rotation. This is a SCREEN only (can miss fits
between samples), not an exact stock-fit solver or construction release.
No generation, correction, or geometry modification.
"""
import argparse
import io
import json
import math
import sys
import tempfile
import zipfile
from pathlib import Path

def inspect(source):
    import numpy as np
    from shapely.geometry import Polygon
    angles = np.deg2rad(np.arange(0,180,.5))
    n = np.column_stack((np.cos(angles),np.sin(angles)))
    axes = np.stack((n,np.column_stack((-n[:,1],n[:,0]))),axis=1)
    output = {}
    with zipfile.ZipFile(source) as z, tempfile.TemporaryDirectory() as td:
        if z.testzip() is not None: raise RuntimeError("ZIP CRC failed")
        root=Path(td)
        for name in z.namelist():
            if name.startswith("frozen/") and name.endswith(".py"):
                dest=root/name
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(z.read(name))
        sys.path.insert(0,str(root/"frozen"))
        try:
            from detail_stone_review import faces,graph,metrics
            for style in "AB":
                with np.load(io.BytesIO(z.read(f"frozen/{style}-seams.npz")),allow_pickle=False) as snap:
                    seams=[snap[k] for k in snap.files]
                records=[]
                for idx,(_,coords,area) in enumerate(faces(graph(seams))):
                    poly=Polygon(coords)
                    hull=np.asarray(poly.convex_hull.exterior.coords)[:-1]
                    projected=np.einsum("pc,aic->api",hull,axes)
                    sizes=np.ptp(projected,axis=1)
                    feasible=bool(np.any(
                        ((sizes[:,0]<=1200)&(sizes[:,1]<=600))|
                        ((sizes[:,1]<=1200)&(sizes[:,0]<=600))))
                    old_edges,old_aspect,_=metrics(coords)
                    records.append({
                        "index":idx,"area_mm2":float(area),
                        "area_over_stock":bool(area>720000+1e-7),
                        "sampled_stock_fit":feasible,
                        "historical_screen_edges":int(old_edges),
                        "historical_screen_aspect":float(old_aspect),
                        "valid_polygon":bool(poly.is_valid),
                    })
                output[style]={
                    "frozen_stone_count":len(records),
                    "domain_area_m2":sum(r["area_mm2"] for r in records)/1e6,
                    "area_over_0_72sqm":sum(r["area_over_stock"] for r in records),
                    "sampled_0_5deg_fit":sum(r["sampled_stock_fit"] for r in records),
                    "sampled_0_5deg_fail":sum(not r["sampled_stock_fit"] for r in records),
                    "area_only_minimum_final_parts":sum(math.ceil((r["area_mm2"]-1e-7)/720000) for r in records),
                    "area_only_minimum_additional_parts":sum(math.ceil((r["area_mm2"]-1e-7)/720000) for r in records)-len(records),
                    "historical_screen_under5":sum(r["historical_screen_edges"]<5 for r in records),
                    "historical_screen_over8":sum(r["historical_screen_edges"]>8 for r in records),
                    "invalid_polygons":sum(not r["valid_polygon"] for r in records),
                    "details":records,
                    "scope":"PRELIMINARY_READ_ONLY; NOT_EXACT_FIT; NOT_CONSTRUCTION_APPROVED",
                }
        finally:
            sys.path.pop(0)
            for m in ("detail_stone_review","detail_stone_geometry"):sys.modules.pop(m,None)
    return output

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("original_history_zip",type=Path)
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    report=json.dumps(inspect(args.original_history_zip),indent=2)+"\n"
    print(report)
    if args.out:args.out.write_text(report,encoding="utf8")
