"""Show why the joint selection cannot clear a failing stone.

The joint selection walks a movable contact along its own source curve and
re-selects the seam shapes for every candidate, then keeps a move only when
the whole layout passes every gate. This probe runs that search directly
and prints each candidate with its remaining violations, so a failure is a
list of numbers rather than a null.

Usage:
    py -3.12 probe_joint.py <fixture.dxf> <seed> [stone_id]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from shapely.affinity import translate

HERE = Path(__file__).resolve().parent
for extra in (HERE.parent / "G0-FIVE-JUNCTIONS",
              HERE.parent / "AB-VISUAL-RESTORE",
              HERE.parent / "G0-BOUNDARY-PROTOTYPE"):
    sys.path.insert(0, str(extra))

import ezdxf  # noqa: E402
from native import collect, outline  # noqa: E402
from regions import ALIGNED, partition  # noqa: E402
from slide import optimize  # noqa: E402
from curve_trial import bind, project, separate  # noqa: E402
from regions import allocate  # noqa: E402
import joint_select as js  # noqa: E402

SUPPORT = HERE.parent / "G0-CURVE-SUPPORT"
PROFILES = HERE.parent / "G0-FIVE-JUNCTIONS" / "profiles.json"
NET = [1170.0, 570.0]


def main() -> int:
    fixture = Path(sys.argv[1])
    seed = int(sys.argv[2])
    wanted = int(sys.argv[3]) if len(sys.argv) > 3 else None
    doc = ezdxf.readfile(fixture)
    curves = collect(doc.modelspace())
    original, segments = outline(curves)
    origin = np.array(original.bounds[:2])
    domain = translate(original, *-origin)
    w, h = domain.bounds[2:]
    profile = json.loads(PROFILES.read_bytes())["A"]
    pts, adj, areas, unit, route = partition(domain, 38, seed, profile, 10 ** 12)
    pts = optimize(pts, adj, w, h, 38, unit, areas / unit ** 2, ALIGNED, NET, domain)
    refs = bind(pts, adj, segments, origin)
    project(pts, curves, refs, origin)
    separate(pts, adj, curves, refs, origin, unit)
    walls, _ = project(pts, curves, refs, origin)
    lines = allocate(pts, adj, "A", seed, profile, unit, NET, 10 ** 12, walls)
    edges = [dict(nodes=e, owners=adj[e], source_interval=refs.get(e), points=list(l.coords))
             for e, l in zip(adj, lines)]
    report = js.layout_report(edges, adj, unit, NET, 38)
    print("violations before:", json.dumps(report["violations"], ensure_ascii=False))
    print("near:", report["near"], "junctions_ok:", report["junctions_ok"])
    focus = {v["id"] for v in report["violations"]}
    if wanted is not None:
        focus = {wanted}
    print("focus:", focus)
    chosen, accepted, _ = js.reselect_seams(edges, profile, seed, focus=focus)
    print("reselect accepted seams:", len(accepted))
    reselected = [dict(e, points=chosen[i]) for i, e in enumerate(edges)]
    rep2 = js.layout_report(reselected, adj, unit, NET, 38)
    print("after reselect violations:", json.dumps(rep2["violations"], ensure_ascii=False))
    for stone in sorted(focus):
        lines_of = [e for e in edges if stone in e["owners"]]
        print(f"  stone {stone}: owned edges={len(lines_of)}")
        for e in lines_of:
            si = e.get("source_interval")
            length = float(np.linalg.norm(np.asarray(e["points"][-1]) - np.asarray(e["points"][0])))
            print(f"    {'BOUNDARY' if si else 'seam':9s} len={length:8.1f} "
                  f"verts={len(e['points'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
