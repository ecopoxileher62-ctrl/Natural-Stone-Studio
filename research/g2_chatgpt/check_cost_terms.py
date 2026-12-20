#!/usr/bin/env python
"""Break the frozen seam cost down, candidate by candidate.

The frozen joint search re-selects a seam shape by the frozen seam cost and
by nothing else.  This script builds the real owner ring of a real seam,
scores the real candidate library of the generator with the frozen cost, and
prints the terms the cost is made of, so the term that decides the shape can
be read rather than guessed.
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
from shapely.geometry import LineString
from shapely.ops import polygonize_full

HERE = pathlib.Path(__file__).resolve().parent
ROOT = pathlib.Path(__file__).resolve().parents[2]
for _frozen in ("development/records/G0-FIVE-JUNCTIONS",
                "development/records/G0-LIVE-REGION",
                "development/records/AB-VISUAL-RESTORE"):
    sys.path.insert(0, str(ROOT / _frozen))
sys.path.insert(0, str(HERE))

import field_joint  # noqa: E402
from field_joint import options  # noqa: E402
from field_sample import GRADER  # noqa: E402
from ring_edges import count  # noqa: E402

FROZEN_FIXTURE = (1170.0, 570.0)


def terms(lines, fixture):
    """The terms the frozen seam cost is made of."""
    polys, cuts, dangles, invalid = polygonize_full(lines)
    if len(polys.geoms) != 1 or not (cuts.is_empty and dangles.is_empty and invalid.is_empty):
        return None
    face = polys.geoms[0]
    if not face.is_valid or face.interiors:
        return None
    q = np.array(face.exterior.coords)[:-1]
    t = np.roll(q, -1, axis=0) - q
    t = t / np.linalg.norm(t, axis=1)[:, None]
    sharp = float(np.max(-np.sum(t * np.roll(t, 1, axis=0), axis=1)))
    g = GRADER.classify("sample", face).measure
    fail = sum(max(0, 5 - n, n - 8) for n in (count(face), g.effective_edge_count))
    poor = max(0.0, 200 - g.effective_width_mm) + max(0.0, g.aspect_ratio - 2.6) * 50
    fit = field_joint.exact_stock_fit(q.tolist(), fixture[0], fixture[1], tolerance=0)
    return {
        "fail": fail * 18,
        "sharp": max(0.0, sharp - .40) ** 2 * 1100 + max(0.0, sharp - .28) ** 2 * 26,
        "poor": 45 + poor if poor else 0.0,
        "fit": 45 + fit.best_violation if not fit.fits else 0.0,
        "width": round(g.effective_width_mm, 1),
        "edges": (count(face), g.effective_edge_count),
    }


def main():
    run_dir = pathlib.Path(sys.argv[1])
    style = sys.argv[2]
    sample = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    factor = float(sys.argv[4])

    profile = json.loads((ROOT / "development/records/G0-FIVE-JUNCTIONS" / "profiles.json")
                         .read_text(encoding="utf-8"))[style]
    geometry = json.loads((run_dir / "actual" / "geometry.json").read_text(encoding="utf-8"))
    edges = geometry["edges"]
    incident = {}
    for index, edge in enumerate(edges):
        for owner in edge["owners"]:
            incident.setdefault(owner, []).append(index)
    internal = [i for i, e in enumerate(edges)
                if len(e["owners"]) == 2 and not e.get("source_interval")]

    for index in internal[:sample]:
        owners = edges[index]["owners"]
        print(f"seam {index}: {len(edges[index]['points'])} points, owners {owners}")
        rng = np.random.default_rng(5)
        candidates = options({"points": np.asarray(edges[index]["points"])},
                              profile, rng, True)
        for label, fixture in (("frozen", FROZEN_FIXTURE),
                               ("scaled", (FROZEN_FIXTURE[0] * factor,
                                           FROZEN_FIXTURE[1] * factor))):
            print(f"  {label} fixture {fixture[0]:.0f}x{fixture[1]:.0f}")
            for ci, candidate in enumerate(candidates):
                totals = []
                detail = None
                for owner in owners:
                    ring = [edges[j]["points"] for j in incident[owner] if j != index]
                    lines = [LineString(pts) for pts in ring] + [LineString(candidate)]
                    row = terms(lines, fixture)
                    if row is None:
                        totals.append(1e7)
                        continue
                    totals.append(sum(row[key] for key in ("fail", "sharp", "poor", "fit")))
                    if detail is None:
                        detail = row
                total = sum(totals)
                if detail is None:
                    print(f"    cand {ci}: npts {len(candidate):3d}  not polygonizable")
                    continue
                print(f"    cand {ci}: npts {len(candidate):3d}  total {total:9.1f}  "
                      f"fail {detail['fail']:.0f} sharp {detail['sharp']:.1f} "
                      f"poor {detail['poor']:.1f} fit {detail['fit']:.1f}  "
                      f"width {detail['width']:.0f} edges {detail['edges']}")


if __name__ == "__main__":
    main()
