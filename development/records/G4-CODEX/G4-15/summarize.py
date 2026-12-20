"""Summarize actual desktop runs, preserving distinctions among the gates."""
from pathlib import Path
import json
import sys
from functools import lru_cache

import numpy as np
from shapely.geometry import Polygon
from measure_stock_reference import measure

root = Path(__file__).resolve().parents[2]
profiles = json.loads((root / "G0-FIVE-JUNCTIONS/profiles.json").read_bytes())
@lru_cache(maxsize=5)
def original_without_largest(style):
    areas = np.sort(measure(style, include_areas=True)["complete_areas_px2"])[:-1]
    return areas / areas.mean()


rows = []
for path in sorted(Path(sys.argv[1]).rglob("result.json")):
    result = json.loads(path.read_bytes())
    row = dict(case=path.parent.name, seconds=result["click_to_render"],
               generated=result["success"], export=result.get("export"), status=result["status"])
    for request in path.parent.glob("runs/*/*/request.json"):
        req = json.loads(request.read_bytes())
        row.update(style=req["style"], stock=req["size"], area_mm2=req["area"], seed=req["seed"])
        report = request.parent / "actual/report.json"
        if report.exists():
            report = json.loads(report.read_bytes())
            row.update({key: report.get(key) for key in (
                "local_pass", "native_unchanged", "cad_delta_mm2", "cad_fragments",
                "wall_drift_mm", "grade_distribution")})
        layout = request.parent / "layout.json"
        if layout.exists():
            layout = json.loads(layout.read_bytes())
            row["effective_seed"] = layout.get("effective_seed", req["seed"])
            scale = layout.get("scale", {})
            row["largest"] = {key: scale.get(key) for key in (
                "reference_peak_mm", "peak_area_mm2", "envelope_mm", "largest_area_mm2",
                "remaining_mm", "actual_peak_ratio", "peak_ratio")}
            areas = np.array([Polygon(face["ring"]).area for face in layout["faces"]])
            pct = [.1, .5, .9]
            row["area_quantiles_10_50_90"] = np.quantile(areas/areas.mean(), pct).tolist()
            original = profiles[req["style"]]["area_quantiles"]
            full = np.quantile(areas/areas.mean(), np.linspace(0., 1., len(original)))
            row["relative_area_quantile_mae"] = float(np.mean(np.abs(full - original)))
            row["largest_to_reference_area"] = float(areas.max()/scale["peak_area_mm2"])
            row["grade_edges_mm"] = scale["grade_edges_mm"]
            remaining = np.sort(areas)[:-1]
            if len(remaining):
                q = np.linspace(0., 1., 21)
                actual = np.quantile(remaining / remaining.mean(), q)
                reference = np.quantile(original_without_largest(req["style"]), q)
                row["remaining_area_quantile_mae"] = float(np.mean(np.abs(actual - reference)))
                row["remaining_area_10_50_90"] = actual[[2, 10, 18]].tolist()
                row["original_remaining_area_10_50_90"] = reference[[2, 10, 18]].tolist()
            row["original_quantiles_10_50_90"] = np.interp(
                pct, np.linspace(0., 1., len(original)), original).tolist()
    rows.append(row)
print(json.dumps(rows, ensure_ascii=False, indent=2))

