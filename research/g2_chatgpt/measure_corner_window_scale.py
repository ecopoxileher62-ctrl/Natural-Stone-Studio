"""Compare the two scale-dependent gates on the same geometry.

The straight-run threshold and the corner merge window both carry absolute
millimetres, but they are not the same kind of rule.

The straight-run threshold is the acceptance criterion: the limit is the
larger of an absolute floor and a share of the seam, so raising the floor
raises the limit and lets the same seam through.

The corner merge window groups the convex turn samples of a ring that lie
within one window of each other.  How many corners a stone has is a
property of its shape, so a stone that is only scaled must keep the count
it had.  This measures that directly: it scales one set of stones and
counts their corners with both windows.
"""
from __future__ import annotations

import collections
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
for extra in ("development/records/AB-VISUAL-RESTORE",
              "development/records/G0-FIVE-JUNCTIONS",
              "development/records/G0-LIVE-REGION",
              "research/g2_chatgpt"):
    sys.path.insert(0, str(ROOT / extra))

import numpy as np  # noqa: E402
from shapely.geometry import LineString  # noqa: E402

import regions  # noqa: E402
import ring_edges  # noqa: E402


def corners_at(edges, incident, owners, scale, window, origin):
    """The corner count of every stone at one scale and one window."""
    ring_edges.WINDOW = window
    out = []
    for owner in owners:
        lines = [LineString((np.array(edges[k]["points"], dtype=float) - origin) * scale + origin)
                 for k in incident[owner]]
        try:
            row = regions.stone(lines)
        except Exception:
            out.append(None)
            continue
        out.append(ring_edges.count(row["face"]))
    return out


def main() -> None:
    tag = sys.argv[1] if len(sys.argv) > 1 else "V_A_1800"
    geometry = json.loads((ROOT / "runs" / tag / "actual" / "geometry.json").read_text(encoding="utf-8"))
    edges = geometry["edges"]
    incident = collections.defaultdict(list)
    for index, edge in enumerate(edges):
        for owner in edge["owners"]:
            incident[owner].append(index)
    owners = list(incident)
    origin = np.array(edges[0]["points"][0])

    print(f"== {tag}: {len(owners)} stones, scaled without changing their shape")
    print("   the edge count of a stone is a property of its shape, so it must")
    print("   not change when only the size changes")
    for scale in (1.0, 1.5, 1.93, 2.5):
        frozen = corners_at(edges, incident, owners, scale, 140.0, origin)
        scaled = corners_at(edges, incident, owners, scale, 140.0 * scale, origin)
        frozen_ok = [x for x in frozen if x is not None]
        scaled_ok = [x for x in scaled if x is not None]

        def outside(values):
            return sum(1 for x in values if x < 5 or x > 8)

        print(f"   {scale:.2f}x  window 140 mm: mean {np.mean(frozen_ok):5.2f} "
              f"outside 5..8 {outside(frozen_ok):3d}/{len(frozen_ok)}")
        print(f"          window scaled:  mean {np.mean(scaled_ok):5.2f} "
              f"outside 5..8 {outside(scaled_ok):3d}/{len(scaled_ok)}")


if __name__ == "__main__":
    main()
