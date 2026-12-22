"""Measure the honeycomb signature of a produced layout against the registered original.

Metrics follow G4-02 (honeycomb and uniformity):
  area CV, p5/p95 of normalised areas, hexagon share, mean interior angle,
  neighbour degree, nearest-neighbour distance CV.
"""
import json, sys
from collections import defaultdict, Counter
from pathlib import Path
import numpy as np
from shapely.geometry import LineString, Polygon
from shapely.ops import polygonize_full

WT = Path(r"D:/02Working software/CHATGPT/碎拼开发工作/_g4_work")
for p in [WT / "development/records/AB-VISUAL-RESTORE",
          WT / "development/records/G0-LIVE-REGION",
          WT / "research/g2_chatgpt"]:
    sys.path.insert(0, str(p))


def build_faces(run):
    geo = json.loads((run / "actual/geometry.json").read_text(encoding="utf8"))
    edges = geo["edges"]
    own = defaultdict(list)
    for i, e in enumerate(edges):
        for o in e["owners"]:
            own[o].append(i)
    faces = []
    for owner in sorted(own):
        polys, _, _, _ = polygonize_full([LineString(edges[j]["points"]) for j in own[owner]])
        if len(polys.geoms) == 1:
            faces.append((owner, polys.geoms[0]))
    return faces


def metrics(faces):
    areas = np.array([f.area for _, f in faces])
    norm = areas / areas.mean()
    cv = float(areas.std() / areas.mean())
    p5, p95 = float(np.quantile(norm, .05)), float(np.quantile(norm, .95))
    # hexagon share: how many faces have six corners
    corners = Counter(len(f.exterior.coords) - 1 for _, f in faces)
    hexagon = corners.get(6, 0) / len(faces)
    # interior angles of the corners
    angles = []
    for _, f in faces:
        ring = np.asarray(f.exterior.coords)[:-1]
        if len(ring) < 3:
            continue
        for k in range(len(ring)):
            a, b, c = ring[k - 1], ring[k], ring[(k + 1) % len(ring)]
            v1, v2 = a - b, c - b
            n1, n2 = np.linalg.norm(v1), np.linalg.norm(v2)
            if n1 < 1e-9 or n2 < 1e-9:
                continue
            cosang = float(np.clip(v1 @ v2 / (n1 * n2), -1, 1))
            angles.append(np.degrees(np.arccos(cosang)))
    angles = np.array(angles)
    # neighbour degree: how many stones touch each stone (shared seams)
    seam_owner = Counter()
    for owner in set(o for _, f in faces for o in ()):  # noqa
        pass
    neighbours = defaultdict(set)
    geo_edges = None
    return dict(stones=len(faces), area_cv=round(cv, 4),
                p5=round(p5, 4), p95=round(p95, 4),
                hexagon_share=round(hexagon, 4),
                corner_count=dict(sorted(corners.items())),
                angle_mean=round(float(angles.mean()), 2),
                angle_std=round(float(angles.std()), 2),
                area_quantiles={str(q): round(float(np.quantile(norm, q)), 4)
                                for q in (0.1, 0.25, 0.5, 0.75, 0.9)})


def seam_stats(run):
    """Neighbour degree and nearest-neighbour distance spread."""
    geo = json.loads((run / "actual/geometry.json").read_text(encoding="utf8"))
    edges = geo["edges"]
    own = defaultdict(list)
    for i, e in enumerate(edges):
        for o in e["owners"]:
            own[o].append(i)
    faces = {}
    for owner in sorted(own):
        polys, _, _, _ = polygonize_full([LineString(edges[j]["points"]) for j in own[owner]])
        if len(polys.geoms) == 1:
            faces[owner] = polys.geoms[0]
    neighbours = defaultdict(set)
    for i, e in enumerate(edges):
        if len(e["owners"]) == 2:
            a, b = e["owners"]
            neighbours[a].add(b)
            neighbours[b].add(a)
    degrees = [len(neighbours[o]) for o in faces]
    cent = {o: f.centroid for o, f in faces.items()}
    items = list(faces.items())
    nn = []
    for o, f in items:
        best = min(np.hypot(cent[o].x - cent[q].x, cent[o].y - cent[q].y)
                   for q in faces if q != o)
        nn.append(best)
    nn = np.array(nn)
    six = sum(1 for d in degrees if d == 6) / len(degrees)
    return dict(degree_mean=round(float(np.mean(degrees)), 3),
                degree_std=round(float(np.std(degrees)), 3),
                share_with_six_neighbours=round(six, 4),
                nn_distance_cv=round(float(nn.std() / nn.mean()), 4))


def original_metrics(style):
    """Registered original: its area spread is the visual target."""
    from measure_stock_reference import measure
    data = measure(style, include_areas=True)
    areas = np.array(data["complete_areas_px2"], dtype=float)
    norm = areas / areas.mean()
    return dict(stones=int(len(areas)),
                area_cv=round(float(areas.std() / areas.mean()), 4),
                p5=round(float(np.quantile(norm, .05)), 4),
                p95=round(float(np.quantile(norm, .95)), 4),
                area_quantiles={str(q): round(float(np.quantile(norm, q)), 4)
                                for q in (0.1, 0.25, 0.5, 0.75, 0.9)})


if __name__ == "__main__":
    import types
    sys.modules.setdefault("cv2", types.ModuleType("cv2"))
    style = sys.argv[2] if len(sys.argv) > 2 else "B"
    run = Path(sys.argv[1])
    faces = build_faces(run)
    out = dict(style=style, run=run.name, produced=metrics(faces), seams=seam_stats(run))
    try:
        out["registered_original"] = original_metrics(style)
    except Exception as exc:
        out["registered_original"] = {"error": f"{type(exc).__name__}: {exc}"}
    print(json.dumps(out, ensure_ascii=False, indent=2))
