#!/usr/bin/env python3
"""Exact replay of the 2026-12-08 archived frozen rectangular A/B, not early balanced PNGs.

Reads original NPZ and original render code from stone-visual-baseline-and-irregular.zip.
Does NOT generate new stones, use seed searches, or modify source geometry.
Any DXF created here is a NEW DERIVED export, NOT historical original CAD.
"""
import argparse
import hashlib
import io
import json
import sys
import tempfile
import zipfile
from pathlib import Path

FROZEN = {
    "A": dict(snapshot="frozen/A-seams.npz", png="frozen/A-contact-fit.png",
              seed_from_archived_README=1022, inner_points=101, fit_weight=0.5),
    "B": dict(snapshot="frozen/B-seams.npz", png="frozen/B-staggered.png",
              seed_from_archived_README=1020, inner_points=80, fit_weight=1.0),
}

def digest(b):
    return hashlib.sha256(b).hexdigest()

def replay(original_zip, destination, derived_dxf=False):
    import numpy as np
    from PIL import Image
    destination.mkdir(parents=True, exist_ok=True)
    report = {}
    with zipfile.ZipFile(original_zip) as z, tempfile.TemporaryDirectory() as temp:
        if z.testzip() is not None:
            raise RuntimeError("Original ZIP failed CRC")
        root = Path(temp)
        for n in z.namelist():
            if n.startswith("frozen/") and n.endswith(".py"):
                p = root/n
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(z.read(n))
        sys.path.insert(0, str(root/"frozen"))
        try:
            import adjust_seam_amplitude as historical
            for style, meta in FROZEN.items():
                raw = z.read(meta["snapshot"])
                with np.load(io.BytesIO(raw), allow_pickle=False) as f:
                    seams = [f[k] for k in f.files]
                output = historical.render(seams)
                reference_bytes = z.read(meta["png"])
                reference = Image.open(io.BytesIO(reference_bytes))
                a, b = np.asarray(output), np.asarray(reference)
                mismatch = int(np.count_nonzero(a != b)) if a.shape == b.shape else -1
                output.save(destination/(style+"-snapshot-replay.png"))
                record = {
                    **meta,
                    "original_archive": original_zip.name,
                    "snapshot_sha256": digest(raw),
                    "original_png_sha256": digest(reference_bytes),
                    "shared_seams": len(seams),
                    "pixel_mismatch": mismatch,
                    "is_original_historical_CAD": False,
                    "construction_gate": "NOT_APPROVED",
                    "formal_120sqm_gate": "NOT_RUN",
                }
                if derived_dxf:
                    import ezdxf
                    d = ezdxf.new("R2010")
                    d.units = 4
                    for layer, aci in (("0A-景观主线", 4), ("OF-填充", 251), ("0F-铺装编号", 7)):
                        d.layers.new(layer, dxfattribs={"color": aci})
                    m = d.modelspace()
                    m.add_lwpolyline([(0,0),(12000,0),(12000,10000),(0,10000)],
                                     close=True, dxfattribs={"layer": "0A-景观主线"})
                    for seam in seams:
                        m.add_lwpolyline(seam.tolist(), close=False, dxfattribs={"layer": "OF-填充"})
                    filename = style+"-DERIVED-NOT-ORIGINAL.dxf"
                    d.saveas(destination/filename)
                    record["derived_dxf"] = filename
                    record["derived_dxf_sha256"] = digest((destination/filename).read_bytes())
                report[style] = record
        finally:
            sys.path.pop(0)
            for name in ("adjust_seam_amplitude","detail_stone_review","detail_stone_geometry"):
                sys.modules.pop(name, None)
    (destination/"frozen-rectangular-replay.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    return report

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("original_archive", type=Path)
    p.add_argument("output_dir", type=Path)
    p.add_argument("--derived-dxf", action="store_true")
    args = p.parse_args()
    result = replay(args.original_archive, args.output_dir, args.derived_dxf)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    raise SystemExit(any(r["pixel_mismatch"] != 0 for r in result.values()))
