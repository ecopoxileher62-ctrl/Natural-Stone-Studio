"""Compare real DXF seams and areas against the registered reference."""
import csv
import json
from pathlib import Path
import sys

import ezdxf
import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import LineString, Polygon

import curve_trial
from fit import source
from measure_stock_reference import measure
from shared_seam_runtime import seam_quality

folder = Path(__file__).resolve().parent
records = folder.parents[1]
prior = records / "G4-WORKBUDDY/G4-20-ACCEPTANCE-MATERIAL/dxf"


def read_drawing(file, ary):
    doc = ezdxf.readfile(file)
    wall, seams = [], []
    for entity in doc.modelspace().query("LWPOLYLINE"):
        coords = [tuple(row) for row in entity.get_points("xy")]
        if entity.dxf.layer == "0A-景观主线":
            wall.append(LineString(coords + [coords[0]] if entity.closed else coords))
        elif entity.dxf.layer == "OF-填充":
            seams.append(LineString(coords))
    bow = np.array([seam_quality.bow_stats(s.coords)["bow_ratio"] for s in seams])
    return wall+seams, dict(stones=len(ary), cv=float(ary.std()/ary.mean()),
                           area_quantiles=np.quantile(ary/ary.mean(), [.1,.5,.9]).tolist(),
                           median_bow=float(np.median(bow)))


def drawing(draw, lines, left, top):
    x0, y0, x1, y1 = lines[0].bounds
    scale = min(590/(x1-x0), 555/(y1-y0))
    for line in lines:
        draw.line([(left+(x-x0)*scale, top+(y1-y)*scale) for x,y in line.coords],
                  fill="#263540", width=1)


out = {}
for case in sys.argv[1:]:
    style = case[0]
    original, digest = source(style)
    areas = np.array(measure(style, include_areas=True)["complete_areas_px2"])
    out.setdefault("original_" + style, dict(
        sha256=digest, cv=float(areas.std()/areas.mean()),
        area_quantiles=np.quantile(areas/areas.mean(), [.1,.5,.9]).tolist(),
    ))
    stock = "1200x1200" if "1200" in case else "900x600"
    schedule = prior.parent / "schedules" / f"{style}-{stock}-stones.csv"
    with schedule.open(encoding="utf-8-sig") as handle:
        before_areas = np.array([float(row["area_mm2"]) for row in csv.DictReader(handle)])
    assert np.isclose(before_areas.sum(), 120e6)
    old, before = read_drawing(prior / f"{style}-{stock}-seed43-network.dxf", before_areas)
    file = folder / case / "plan.dxf"
    if not file.exists():
        out[case] = dict(old=before, candidate=None)
        continue
    layout = json.loads(next(file.parent.rglob("layout.json")).read_bytes())
    after_areas = np.array([Polygon(face["ring"]).area for face in layout["faces"]])
    new, after = read_drawing(file, after_areas)
    out[case] = dict(old=before, candidate=after)
    panel = Image.new("RGB", (1920, 660), "white")
    src = Image.open(original).convert("RGB")
    src.thumbnail((600,555), Image.Resampling.LANCZOS)
    panel.paste(src, (20,85))
    draw = ImageDraw.Draw(panel)
    for x, label in [(20, f"REGISTERED ORIGINAL {style}"), (660, f"WORKBUDDY {stock}"),
                     (1300, f"CANDIDATE {stock}")]:
        draw.text((x, 28), label, fill="#263540")
    for x, metrics in [(660,before), (1300,after)]:
        draw.text((x,50), f"{metrics['stones']} stones   CV {metrics['cv']:.3f}   "
                         f"Median bow {metrics['median_bow']:.3f}", fill="#263540")
    drawing(draw, old, 660, 85)
    drawing(draw, new, 1300, 85)
    panel.save(folder / f"{case}-visual.png")
print(json.dumps(out, indent=2))
