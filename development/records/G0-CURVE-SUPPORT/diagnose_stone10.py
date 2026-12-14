"""WorkBuddy focus diagnosis: bulge round-2 stone 10 counts 9/9.

Read-only. Reproduces the stone face from stored geometry.json, reports the
nine semantic corners (ring_edges) and the nine measure corners, plus every
shared seam of stone 10 with its endpoint coordinates, so Codex can see which
adjacent shared seam carries the extra semantic turn. No thresholds touched.
"""
from __future__ import annotations
import json
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import LineString

R = Path(__file__).resolve().parent
DATA = R / "work" / "corrected" / "bulge"
sys.path.insert(0, str(R.parent / "G0-LIVE-REGION"))
sys.path.insert(0, str(R.parent / "G0-FIVE-JUNCTIONS"))
sys.path.insert(0, str(R.parent / "AB-VISUAL-RESTORE"))

from five import audit  # noqa: E402
from field_limits import stone  # noqa: E402
from ring_edges import corners, ring_groups, count  # noqa: E402


def main():
    g = json.loads((DATA / "geometry.json").read_bytes())
    adj = {tuple(e["nodes"]): e["owners"] for e in g["edges"]}
    lines = [LineString(e["points"]) for e in g["edges"]]

    state = stone([l for l, o in zip(lines, adj.values()) if 10 in o])
    face = state["face"]
    measure = state["measure"]

    # semantic corners under ring_edges (count A) and measure corners (count B)
    semantic = corners(face)
    groups = ring_groups(face)
    group_detail = [
        {
            "corner_xy": [round(float(v[2][0]), 9), round(float(v[2][1]), 9)],
            "turn_deg": round(float(v[1]), 6),
            "arclen_mm": round(float(v[0]), 6),
            "members": len(grp),
        }
        for grp in groups
        for v in [max(grp, key=lambda x: x[1])]
    ]

    # shared seams of stone 10: node ids, owners, endpoints, source curve handle
    seams = []
    for idx, (edge, owners) in enumerate(adj.items()):
        if 10 not in owners:
            continue
        e = g["edges"][idx]
        pts = e["points"]
        src = e.get("source_interval")
        handle = g["spans"][src[0]]["handle"] if src else "internal"
        seams.append({
            "edge_index": idx,
            "nodes": list(edge),
            "other_owners": [o for o in owners if o != 10],
            "source_handle": handle,
            "is_boundary": bool(src),
            "start_xy": [round(float(pts[0][0]), 6), round(float(pts[0][1]), 6)],
            "end_xy": [round(float(pts[-1][0]), 6), round(float(pts[-1][1]), 6)],
            "n_points": len(pts),
        })

    # Every semantic corner matched to nearest shared-seam endpoint, so a
    # corner landing strictly inside a seam (not at its ends) is visible.
    matched = []
    for c in semantic:
        best = None
        for s in seams:
            e = g["edges"][s["edge_index"]]
            arr = np.array(e["points"])
            d = np.linalg.norm(arr - np.array(c), axis=1).min()
            if best is None or d < best[0]:
                best = (d, s["edge_index"], s["source_handle"], s["is_boundary"])
        matched.append({
            "corner_xy": [round(float(c[0]), 6), round(float(c[1]), 6)],
            "nearest_seam_mm": round(float(best[0]), 6),
            "seam_edge": best[1],
            "seam_source": best[2],
            "seam_boundary": best[3],
        })

    out = {
        "case": "bulge / corrected round 2 / stone 10",
        "counts": [count(face), measure.effective_edge_count],
        "semantic_corner_count": len(semantic),
        "semantic_corners": [[round(float(x), 6), round(float(y), 6)] for x, y in semantic],
        "corner_groups": group_detail,
        "shared_seams": seams,
        "corner_to_seam": matched,
        "width_mm": measure.effective_width_mm,
        "aspect": measure.aspect_ratio,
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
