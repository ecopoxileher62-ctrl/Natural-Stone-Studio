"""Summarize actual desktop runs, preserving distinctions among the gates."""
from pathlib import Path
import json
import sys

import numpy as np
from shapely.geometry import Polygon

root = Path(__file__).resolve().parents[2]
profiles = json.loads((root / "G0-FIVE-JUNCTIONS/profiles.json").read_bytes())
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
            row["original_quantiles_10_50_90"] = np.interp(
                pct, np.linspace(0., 1., len(original)), original).tolist()
    rows.append(row)
print(json.dumps(rows, ensure_ascii=False, indent=2))

