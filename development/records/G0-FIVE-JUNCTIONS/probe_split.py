"""Try the stone split on a produced layout and check the result.

The split runs on the real edge list of a real layout. Afterwards the
whole layout is polygonised again and every stone is measured, so the
result is a layout that can be judged rather than a single face.

Usage:
    py -3.12 probe_split.py <geometry.json>
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
for extra in (HERE, HERE.parent / "AB-VISUAL-RESTORE"):
    sys.path.insert(0, str(extra))

from field_locked import bootstrap  # noqa: E402
bootstrap()

import split_overflow as so  # noqa: E402


def main() -> int:
    path = Path(sys.argv[1])
    data = json.loads(path.read_text(encoding="utf-8"))
    edges = [dict(e, owners=list(e["owners"]), points=list(e["points"]))
             for e in data["edges"]]
    print(f"layout: {len(edges)} edges")
    owners = defaultdict(list)
    for j, e in enumerate(edges):
        for o in e["owners"]:
            owners[o].append(j)
    over = [s for s, js in owners.items()
            if len(js) > so.MAX_EDGES]
    print("stones owning more than eight edges:", over)

    before = {}
    for s in over:
        face = so.face_of(edges, s)
        if face is not None:
            before[s] = so.measure(face)
    print("before:", json.dumps(before, ensure_ascii=False))

    edges, report = so.split_overflow_stones(edges, budget=120.0)
    print("report:", json.dumps(report, ensure_ascii=False))

    # Check the whole layout after the split.
    from shapely.geometry import LineString
    from shapely.ops import polygonize_full
    lines = [LineString(e["points"]) for e in edges]
    polys, cuts, dangles, invalid = polygonize_full(lines)
    print("faces after:", len(polys.geoms),
          "cuts", len(cuts.geoms) if hasattr(cuts, "geoms") else cuts,
          "dangles", len(dangles.geoms) if hasattr(dangles, "geoms") else dangles,
          "invalid", len(invalid.geoms) if hasattr(invalid, "geoms") else invalid)
    owners = defaultdict(list)
    for j, e in enumerate(edges):
        for o in e["owners"]:
            owners[o].append(j)
    bad = []
    for s, js in owners.items():
        face = so.face_of(edges, s)
        if face is None:
            bad.append((s, "no face"))
            continue
        m = so.measure(face)
        if not so.acceptable(m):
            bad.append((s, m))
    print("stones outside the gate after the split:", len(bad))
    for row in bad[:6]:
        print("  ", row)
    return 0


if __name__ == "__main__":
    sys.exit(main())
