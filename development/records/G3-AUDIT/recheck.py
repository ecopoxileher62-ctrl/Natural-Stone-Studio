"""Read-only audit for #75. Run with Python from any checkout, without generation."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys

import ezdxf

ROOT = Path(__file__).resolve().parents[3]
RECORDS = ROOT / "development/records"
sys.path.insert(0, str(RECORDS / "G0-FIVE-JUNCTIONS"))
sys.path.insert(0, str(ROOT / "research/g2_chatgpt"))
from audit_construction_dxf import audit
from multi_outer_source import partition_source_loops


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify(root):
    entries = read(root / "SHA256SUMS.json")
    totals = Counter()
    mismatches = []
    for name, info in entries.get("files", entries).items():
        raw = (root / name).read_bytes()
        target = info if isinstance(info, str) else info["sha256"]
        variants = {"raw": raw}
        if b"\x00" not in raw:
            lf = raw.replace(b"\r\n", b"\n")
            variants.update(LF=lf, CRLF=lf.replace(b"\n", b"\r\n"))
        for kind, data in variants.items():
            if sha256(data).hexdigest() == target and (isinstance(info, str) or len(data) == info["bytes"]):
                totals[kind] += 1
                break
        else:
            mismatches.append(name)
    return {"matching": totals, "unmatched": mismatches}


def check():
    g2 = RECORDS / "G2-WORKBUDDY/G2-120M2-BASEMARK-20261217"
    g3 = RECORDS / "G3-WORKBUDDY/G2-27-MULTI-OUTER-DIAGNOSTIC-20261217"
    manifests = {root.name: verify(root) for root in (g2, g3)}
    params = read(g2 / "run-params.json")
    width, height = params["width_mm"], params["height_mm"]
    cad = audit(g2 / "construction.dxf", width, height)
    saved = read(g2 / "dxf-audit.json")
    cad.pop("path")
    saved.pop("path")
    summary = read(g3 / "summary.json")
    original = (g3 / "source-multi-outer.dxf").read_bytes()
    part = partition_source_loops(original)
    drawing = ezdxf.readfile(g3 / "batch/combined-network.dxf")
    counts = Counter(e.dxf.layer for e in drawing.modelspace())
    geometry = []
    for n, row in enumerate(summary["regions"], 1):
        result = read(g3 / f"batch/region-{n:03}/g1-generation-result.json")
        geometry.append({"faces": len(result["geometry"]["faces"]), "seams": len(result["geometry"]["seams"])})
    checks = {
        "manifest_content": all(not r["unmatched"] for r in manifests.values()),
        "g2_dxf": cad["pass"] is True and cad == saved,
        "g3_source": part["source_asset_sha256"] == summary["source_asset_sha256"],
        "g3_regions": part["region_count"] == 2 and part["loop_count"] == 3,
        "g3_dxf": drawing.units == 4 and not drawing.audit().errors and counts == summary["combined_layer_counts"],
        "g3_results": geometry == [{"faces": 38, "seams": 90}, {"faces": 26, "seams": 55}]
                      and counts["OF-填充"] == sum(g["seams"] for g in geometry),
    }
    print(json.dumps(dict(checks=checks, manifests=manifests, area_m2=width * height / 1e6,
                          g2_cad=cad, g3_layers=counts, g3_children=geometry,
                          g3_hole_mm2_before=summary["partition"]["loop_areas_mm2"][-1],
                          g3_hole_mm2_now=part["loop_areas_mm2"][-1]), indent=2, ensure_ascii=False))
    return all(checks.values())


if __name__ == "__main__":
    sys.exit(0 if check() else 1)
