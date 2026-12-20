#!/usr/bin/env python
"""Which candidate does the frozen seam cost prefer, at each stone size?

The frozen joint search re-selects a seam shape by the frozen seam cost and
by nothing else: there is no preference term to keep a curved shape.  The
cost asks whether the stone fits a historical rectangle of 1170 x 570 mm and
charges 45 plus the violation when it does not.  A straight seam always fits
such a rectangle, because a segment fits every rectangle.

This script scores the real candidate library of the real internal seams of a
run with the frozen cost and with a cost whose fixture is in the stone scale
of the run, and reports how often the straight candidate wins.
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


def cost_with(lines, fixture):
    """The frozen seam cost, with the fixture of the caller's choosing."""
    polys, cuts, dangles, invalid = polygonize_full(lines)
    if len(polys.geoms) != 1 or not (cuts.is_empty and dangles.is_empty and invalid.is_empty):
        return 1e7
    face = polys.geoms[0]
    if not face.is_valid or face.interiors:
        return 1e7
    q = np.array(face.exterior.coords)[:-1]
    t = np.roll(q, -1, axis=0) - q
    t = t / np.linalg.norm(t, axis=1)[:, None]
    sharp = np.max(-np.sum(t * np.roll(t, 1, axis=0), axis=1))
    g = GRADER.classify("sample", face).measure
    fail = sum(max(0, 5 - n, n - 8) for n in (count(face), g.effective_edge_count))
    poor = max(0.0, 200 - g.effective_width_mm) + max(0.0, g.aspect_ratio - 2.6) * 50
    fit = field_joint.exact_stock_fit(q.tolist(), fixture[0], fixture[1], tolerance=0)
    return (fail * 18 + max(0.0, sharp - .40) ** 2 * 1100 + max(0.0, sharp - .28) ** 2 * 26
            + (45 + poor if poor else 0) + (45 + fit.best_violation if not fit.fits else 0))


def main():
    run_dir = pathlib.Path(sys.argv[1])
    style = sys.argv[2]
    sample = int(sys.argv[3]) if len(sys.argv) > 3 else 10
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
    straight_index_count = 0
    frozen_straight = scaled_straight = 0
    for index in internal[:sample]:
        owners = edges[index]["owners"]
        rings = [[edges[j]["points"] for j in incident[owner] if j != index] for owner in owners]
        rng = np.random.default_rng(5)
        candidates = options({"points": np.asarray(edges[index]["points"])},
                              profile, rng, True)
        scores = {}
        for label, fixture in (("frozen", FROZEN_FIXTURE),
                               ("scaled", (FROZEN_FIXTURE[0] * factor,
                                           FROZEN_FIXTURE[1] * factor))):
            totals = []
            for candidate in candidates:
                total = 0.0
                for ring in rings:
                    lines = [LineString(pts) for pts in ring] + [LineString(candidate)]
                    total += cost_with(lines, fixture)
                totals.append(total)
            scores[label] = int(np.argmin(totals))
        straight = len(candidates) - 1
        frozen_straight += scores["frozen"] == straight
        scaled_straight += scores["scaled"] == straight
        straight_index_count += 1
    print(f"run {run_dir.name} style {style}: {straight_index_count} internal seams sampled")
    print(f"  the straight candidate wins: frozen {frozen_straight}, "
          f"scaled {scaled_straight}")


if __name__ == "__main__":
    main()
