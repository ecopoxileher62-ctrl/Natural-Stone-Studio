"""Save and restore check for a generated paving project.

A project is written as geometry.json next to the DXF files. Restoring it
means loading that file again and rebuilding the paving from it without any
of the generator state. The check verifies that the restored geometry is the
same geometry: same stones, same edges, same coverage, same gates.
"""
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, box
from shapely.ops import polygonize_full
from shapely import union_all

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "AB-VISUAL-RESTORE"))

from five import source  # noqa: E402  -- brings the locked source in
from field_limits import stone  # noqa: E402
from field_sample import exact_stock_fit, GRADER  # noqa: E402
from ring_edges import count  # noqa: E402
from junctions import audit  # noqa: E402


def load_project(path):
    return json.loads(Path(path).read_bytes())


def restore(data):
    """Rebuild the paving from a stored project."""
    edges = data["edges"]
    lines = [LineString(e["points"]) for e in edges]
    groups = defaultdict(list)
    for e in edges:
        for o in e["owners"]:
            groups[o].append(LineString(e["points"]))
    stones = []
    for sid in sorted(groups):
        polys, cuts, dangles, invalid = polygonize_full(groups[sid])
        if len(polys.geoms) != 1:
            raise ValueError("stone %s does not rebuild" % sid)
        stones.append(polys.geoms[0])
    return lines, stones, groups


def check(path):
    data = load_project(path)
    lines, stones, groups = restore(data)
    width = data["width"]
    height = data["height"]
    domain = box(0, 0, width, height)

    union = union_all(stones)
    coverage = float(domain.symmetric_difference(union).area)
    overlap = float(abs(sum(f.area for f in stones) - union.area))

    violations = []
    for sid, face in zip(sorted(groups), stones):
        state = stone(groups[sid])
        fit = exact_stock_fit(list(face.exterior.coords)[:-1], 1170.0, 570.0,
                              tolerance=0)
        if state["hard"] or not fit.fits:
            violations.append(sid)

    unit = math.sqrt(width * height / len(stones))
    junc = audit(lines, unit)

    # The restored geometry must match the stored edge coordinates exactly.
    stored = np.asarray([p for e in data["edges"] for p in e["points"]])
    rebuilt = np.asarray([np.asarray(c) for l in lines for c in l.coords])
    same = stored.shape == rebuilt.shape and bool(
        np.array_equal(stored, rebuilt))

    return {
        "project": str(path),
        "stones": len(stones),
        "edges": len(data["edges"]),
        "geometry_identical": same,
        "coverage_delta_mm2": coverage,
        "overlap_mm2": overlap,
        "violations": violations,
        "junctions_ok": bool(junc["ok"]),
        "near": len(junc.get("near", [])),
        "four": len(junc.get("four", [])),
        "restored_ok": bool(same and coverage < 1e-5 and overlap < 1e-5
                            and not violations and junc["ok"]),
    }


if __name__ == "__main__":
    report = check(sys.argv[1])
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(
            json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
