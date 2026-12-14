"""Diagnostic for one seam of one accepted sample (development aid)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
FIVE = HERE.parent / "G0-FIVE-JUNCTIONS"
AB = HERE.parent / "AB-VISUAL-RESTORE"
for _path in (str(FIVE), str(AB), str(HERE)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from field_locked import bootstrap  # noqa: E402

bootstrap()
import seam_curvature  # noqa: E402
import seam_quality  # noqa: E402


def main():
    sample = Path(sys.argv[1])
    style = sys.argv[2]
    edge_index = int(sys.argv[3])
    thresholds = seam_quality.load_thresholds(HERE / "thresholds.json")
    style_thresholds = seam_quality.style_thresholds(thresholds, style)
    profile = json.loads((FIVE / "profiles.json").read_bytes())[style]
    data = json.loads((sample / "geometry.json").read_bytes())
    edge = data["edges"][edge_index]
    points = edge["points"]
    metrics = seam_quality.seam_metrics(points, style_thresholds, style)
    print("edge", edge_index, "owners", edge["owners"], "points", len(points))
    print("  failures", metrics["failures"])
    print("  run", {k: round(v, 3) if isinstance(v, float) else v
                     for k, v in metrics["straight_run"].items() if k != "start_point"})
    print("  bow", {k: round(v, 5) for k, v in metrics["bow"].items()})
    print("  curvature", {k: (round(v, 3) if isinstance(v, float) else v)
                           for k, v in metrics["curvature"].items()})
    rng = np.random.default_rng([43, 20261214, ord(style)])
    links = {}
    for e in data["edges"]:
        for o in e["owners"]:
            links.setdefault(o, []).append(e)
    centroids = {}
    from shapely.geometry import LineString
    from shapely.ops import polygonize_full
    for stone, owned in links.items():
        faces = polygonize_full([LineString(e["points"]) for e in owned])[0]
        if len(faces.geoms):
            face = max(faces.geoms, key=lambda g: g.area)
            centroids[stone] = (face.centroid.x, face.centroid.y)
    unit = float(np.sqrt(data["width"] * data["height"] / data["stones"]))
    for index, candidate in enumerate(seam_curvature.candidates_for_seam(
            points, profile, rng, style_thresholds)):
        trial = [dict(e) for e in data["edges"]]
        trial[edge_index]["points"] = [list(p) for p in candidate["points"]]
        mapping, reason = seam_curvature.rebuild_and_validate(
            data, trial, set(edge["owners"]), centroids, unit)
        detail = ""
        if mapping is not None:
            detail = " edges=" + ",".join(
                f"{stone}:{_edge_counts(mapping[stone])}" for stone in sorted(edge["owners"]))
        else:
            detail = " (rejected)"
        print(f"  candidate {index} {candidate.get('family')} sign={candidate.get('sign')} "
              f"strength={candidate.get('strength')} factor={candidate.get('factor')} "
              f"gain={candidate.get('gain')} "
              f"failures={candidate['metrics']['failures']} "
              f"run={candidate['metrics']['straight_run']['length_mm']:.1f} "
              f"bow={candidate['metrics']['bow']['bow_ratio']:.4f} rebuild={reason}{detail}")


def _edge_counts(face):
    from curve_machining import measure
    row = measure(face)
    return f"effective={row['effective_edges']} circular={row['circular_edges']}"


if __name__ == "__main__":
    main()
