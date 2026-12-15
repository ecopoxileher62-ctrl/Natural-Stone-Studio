"""Diagnose why a bent seam adds a corner cluster to its owning stones.

For one accepted sample the script compares the corner clusters of every
stone before and after the public rule runs, and prints the stones whose
cluster count changed together with the cluster spans.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, ".")
sys.path.insert(0, "../AB-VISUAL-RESTORE")
sys.path.insert(0, "../G0-FIVE-JUNCTIONS")

import numpy as np  # noqa: E402
from shapely.geometry import LineString  # noqa: E402
from shapely.ops import polygonize_full  # noqa: E402

from field_locked import bootstrap  # noqa: E402

bootstrap()

import seam_curvature as sc  # noqa: E402
import seam_quality as sq  # noqa: E402
from ring_edges import ring_groups  # noqa: E402


def faces_of(edges):
    links = {}
    for edge in edges:
        for owner in edge["owners"]:
            links.setdefault(owner, []).append(edge)
    out = {}
    for stone, owned in links.items():
        lines = [LineString(e["points"]) for e in owned if len(e.get("points") or []) > 1]
        polys = polygonize_full(lines)[0]
        if len(polys.geoms):
            out[stone] = max(polys.geoms, key=lambda g: g.area)
    return out


def clusters(face):
    out = []
    for group in ring_groups(face):
        out.append((round(sum(t for _, t, _ in group), 3),
                    round(group[-1][0] - group[0][0], 1),
                    len(group)))
    return out


def main(sample, style, seed):
    folder = Path(sample)
    data = json.loads((folder / "geometry.json").read_bytes())
    thresholds = sq.load_thresholds(Path("thresholds.json"))
    style_thresholds = sq.style_thresholds(thresholds, style)
    profile = json.loads(Path("../G0-FIVE-JUNCTIONS/profiles.json").read_bytes())[style]
    rng = np.random.default_rng([seed, 20261214, ord(style)])

    before = faces_of(data["edges"])
    before_clusters = {s: clusters(f) for s, f in before.items()}

    repaired, coordination = sc.coordinate_shared_seams(
        data, style, profile, thresholds, rng)
    after = faces_of(repaired["edges"])

    print(f"== {folder} style {style}")
    print(f"   fixed {coordination['fixed']} unresolved {len(coordination['unresolved'])}")
    for stone in sorted(before):
        a = before_clusters[stone]
        b = clusters(after[stone])
        if len(a) == len(b):
            continue
        print(f"   stone {stone}: {len(a)} -> {len(b)} clusters")
        print(f"      before {a}")
        print(f"      after  {b}")
    return repaired


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]))
