"""Measure size mixing against archived desktop geometry."""
import json
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon


def analyze(folder):
    layout = json.loads(next(folder.rglob("layout.json")).read_bytes())
    geometry = json.loads(next(folder.rglob("geometry.json")).read_bytes())
    areas = {f["id"]: Polygon(f["ring"]).area for f in layout["faces"]}
    ranked = sorted(areas, key=lambda owner: (areas[owner], owner))
    tail = round(.2 * len(areas))
    small, large = set(ranked[:tail]), set(ranked[-tail:])
    adjacent = set()
    small_small = 0
    small_large = 0
    for edge in geometry["edges"]:
        if len(edge["owners"]) != 2:
            continue
        a, b = edge["owners"]
        if a in small and b in small:
            small_small += 1
        if a in small and b in large:
            adjacent.add(a)
            small_large += 1
        if b in small and a in large:
            adjacent.add(b)
            small_large += 1
    values = np.asarray(list(areas.values()))
    return dict(seed=geometry["seed"], stones=len(areas), deviations=len(layout["deviations"]),
                size_cv=float(values.std()/values.mean()), small_small=small_small,
                small_large=small_large, small_with_large=len(adjacent), small_count=tail)


print(json.dumps({p: analyze(Path(p)) for p in sys.argv[1:]}, indent=2))
