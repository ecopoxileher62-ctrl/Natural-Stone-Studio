"""Compare the product level gates before and after the public rule.

For every accepted five style sample the script measures, on the original
geometry and on the geometry after the public rule ran:

* the stones outside the effective edge band,
* the stones that no longer fit the 1170 x 570 raw block,
* the area drift of every stone,
* the junction audit result.

The point is to know exactly which gates the rule touches and which it does
not, so nothing is reported as a regression that was already there.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, ".")
sys.path.insert(0, "../AB-VISUAL-RESTORE")
sys.path.insert(0, "../G0-FIVE-JUNCTIONS")

import numpy as np  # noqa: E402

import seam_quality as sq  # noqa: E402

ACCEPTED = Path(r"D:/02Working software/CHATGPT/碎拼开发工作/_nss_seam_quality/accepted")

CASES = [
    ("local/A43", "A", 43), ("local/A45", "A", 45),
    ("v2/A43", "A", 43), ("v2/A44", "A", 44), ("v2/A45", "A", 45),
    ("v2/B43", "B", 43), ("v2/B44", "B", 44), ("v2/B45", "B", 45),
    ("v2/C43", "C", 43), ("v2/C44", "C", 44), ("v2/C45", "C", 45),
    ("v2/D43", "D", 43), ("v2/D44", "D", 44), ("v2/D45", "D", 45),
    ("v2/E43", "E", 43), ("v2/E44", "E", 44), ("v2/E45", "E", 45),
]


def faces_of(edges):
    from shapely.geometry import LineString
    from shapely.ops import polygonize_full
    links = {}
    for edge in edges:
        for owner in edge["owners"]:
            links.setdefault(owner, []).append(edge)
    out = {}
    for stone, owned in links.items():
        lines = [LineString(e["points"]) for e in owned if len(e.get("points") or []) > 1]
        polys = polygonize_full(lines)[0]
        if len(polys.geoms):
            out[stone] = max(polys.geoms, key=lambda g: g.area)
    return out


def main():
    from shapely.geometry import LineString
    from field_locked import bootstrap
    bootstrap()
    from ring_edges import count
    from curve_machining import measure
    from junctions import audit
    import seam_curvature as sc

    thresholds = sq.load_thresholds(Path("thresholds.json"))
    profiles = json.loads(Path("../G0-FIVE-JUNCTIONS/profiles.json").read_bytes())

    totals = dict(before_out=0, after_out=0, before_stock=0, after_stock=0,
                  before_audit=0, after_audit=0)
    for name, style, seed in CASES:
        folder = ACCEPTED / name
        data = json.loads((folder / "geometry.json").read_bytes())
        style_thresholds = sq.style_thresholds(thresholds, style)
        profile = profiles[style]
        rng = np.random.default_rng([seed, 20261214, ord(style)])
        unit = float(np.sqrt(data["width"] * data["height"] / data["stones"]))

        def state(edges):
            faces = faces_of(edges)
            out_band = [s for s, f in faces.items() if not 5 <= count(f) <= 8]
            stock = []
            areas = {}
            for s, f in faces.items():
                row = measure(f)
                if "STOCK_FIT_FAILED" in (row.get("hard_failures") or []):
                    stock.append(s)
                areas[s] = f.area
            lines = [LineString(e["points"]) for e in edges
                     if len(e.get("points") or []) > 1]
            rep = audit(lines, unit)
            return out_band, stock, areas, rep

        b_band, b_stock, b_area, b_audit = state(data["edges"])
        repaired, coordination = sc.coordinate_shared_seams(
            data, style, profile, thresholds, rng)
        a_band, a_stock, a_area, a_audit = state(repaired["edges"])

        drift = 0.0
        for s, area in a_area.items():
            if s in b_area and b_area[s] > 0:
                drift = max(drift, abs(area - b_area[s]) / b_area[s])

        totals["before_out"] += len(b_band)
        totals["after_out"] += len(a_band)
        totals["before_stock"] += len(b_stock)
        totals["after_stock"] += len(a_stock)
        totals["before_audit"] += 0 if b_audit["ok"] else 1
        totals["after_audit"] += 0 if a_audit["ok"] else 1

        flag = ""
        if len(a_band) > len(b_band) or len(a_stock) > len(b_stock) or not a_audit["ok"]:
            flag = "  <== changed"
        print(f"{name:10} band {len(b_band)}->{len(a_band)}  stock {len(b_stock)}->{len(a_stock)}"
              f"  audit {b_audit['ok']}->{a_audit['ok']}  max drift {drift:.4f}"
              f"  fixed {coordination['fixed']} unresolved {len(coordination['unresolved'])}{flag}")
        if len(a_stock) > len(b_stock):
            print(f"           new stock blocked: {sorted(set(a_stock) - set(b_stock))}")
        if not a_audit["ok"]:
            print(f"           audit: {json.dumps(a_audit)[:300]}")
    print("totals", json.dumps(totals))


if __name__ == "__main__":
    main()
