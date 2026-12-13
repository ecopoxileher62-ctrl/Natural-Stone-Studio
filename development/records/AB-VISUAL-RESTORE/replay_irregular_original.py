#!/usr/bin/env python3
"""Repaint archived Dec 8 irregular seams WITHOUT regenerating stones or trial seeds.

Usage:
  python replay_irregular_original.py stone-visual-baseline-and-irregular.zip output-dir
  python replay_irregular_original.py stone-visual-baseline-and-irregular.zip output-dir --derived-dxf

Requires numpy, Pillow, scipy (historical scripts), optionally ezdxf.
Uses only original source and NPZ snapshots; never imports new generator packages.
"""
import argparse
import hashlib
import io
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

def sha(data):
    return hashlib.sha256(data).hexdigest()

def replay(archive, dest, derived_dxf=False):
    import numpy as np
    from PIL import Image
    dest.mkdir(parents=True,exist_ok=True)
    evidence={}
    with ZipFile(archive) as z, TemporaryDirectory(prefix="nss-original-") as td:
        if z.testzip() is not None:
            raise ValueError("Failed ZIP CRC")
        root=Path(td)
        for name in z.namelist():
            if name.startswith(("frozen/","experiment/")) and name.endswith(".py"):
                path=root/name
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes(z.read(name))
        sys.path[:0]=[str(root/"experiment"),str(root/"frozen")]
        try:
            import irregular_paving as original
            for case in ["A-L","B-L","A-angled","B-angled"]:
                info=json.loads(z.read("experiment/"+case+".json"))
                source=z.read("experiment/"+case+".npz")
                with np.load(io.BytesIO(source),allow_pickle=False) as snap:
                    lines=[snap[key] for key in snap.files]
                boundary=np.asarray(info["boundary_vertices_mm"],dtype=float)
                original.review.BOUNDARY=boundary
                image=original.render(lines,boundary)
                approved=Image.open(io.BytesIO(z.read("experiment/"+case+".png")))
                a=np.asarray(image);b=np.asarray(approved)
                pixel_mismatch=int(np.count_nonzero(a!=b)) if a.shape==b.shape else -1
                output=dest/(case+"-snapshot-replay.png")
                image.save(output)
                record={
                    "case":case,"selected_seed":info["seed"],
                    "generated_seeds":info["generated_seeds"],
                    "stone_count":info["stones"],"seam_count":len(lines),
                    "snapshot_sha256":sha(source),
                    "original_png_sha256":sha(z.read("experiment/"+case+".png")),
                    "pixel_mismatch":pixel_mismatch,
                    "original_cad_recovered":False,
                    "construction_approved":False
                }
                if derived_dxf:
                    import ezdxf
                    drawing=ezdxf.new("R2010");drawing.units=4
                    for layer,color in (("0A-景观主线",4),("OF-填充",251),("0F-铺装编号",7)):
                        drawing.layers.new(layer,dxfattribs={"color":color})
                    model=drawing.modelspace()
                    model.add_lwpolyline(boundary.tolist(),close=True,dxfattribs={"layer":"0A-景观主线"})
                    for line in lines:
                        model.add_lwpolyline(line.tolist(),close=False,dxfattribs={"layer":"OF-填充"})
                    path=dest/(case+"-DERIVED-NOT-ORIGINAL.dxf")
                    drawing.saveas(path)
                    record["derived_dxf_sha256"]=sha(path.read_bytes())
                evidence[case]=record
        finally:
            del sys.path[:2]
    (dest/"replay-report.json").write_text(json.dumps(evidence,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    return evidence

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("output_dir",type=Path)
    parser.add_argument("--derived-dxf",action="store_true")
    args=parser.parse_args()
    evidence=replay(args.archive,args.output_dir,args.derived_dxf)
    print(json.dumps(evidence,ensure_ascii=False,indent=2))
    if any(row["pixel_mismatch"] !=0 for row in evidence.values()):
        raise SystemExit(1)
