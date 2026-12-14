"""Count the stones outside the effective edge band before and after the rule.

For every accepted five style sample the script measures the corner cluster
count of every stone in the original field and in the field after the public
rule ran, and reports the difference.  This is the decisive measurement for the
regression: did the bend push stones out of the band, or were they out already?
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, ".")
sys.path.insert(0, "../AB-VISUAL-RESTORE")
sys.path.insert(0, "../G0-FIVE-JUNCTIONS")

import numpy as np  # noqa: E402

import seam_quality as sq  # noqa: E402

ACCEPTED = Path(r"D:/02Working software/CHATGPT/碎拼开发工作/_nss_seam_quality/accepted")

CASES = [
    ("local/A43", "A", 43),
    ("local/A45", "A", 45),
    ("v2/A43", "A", 43),
    ("v2/A44", "A", 44),
    ("v2/A45", "A", 45),
    ("v2/B43", "B", 43),
    ("v2/B44", "B", 44),
    ("v2/B45", "B", 45),
    ("v2/C43", "C", 43),
    ("v2/C44", "C", 44),
    ("v2/C45", "C", 45),
    ("v2/D43", "D", 43),
    ("v2/D44", "D", 44),
    ("v2/D45", "D", 45),
    ("v2/E43", "E", 43),
    ("v2/E44", "E", 44),
    ("v2/E45", "E", 45),
]


def faces_of(edges):
    from shapely.geometry import LineString
    from shapely.ops import polygonize_full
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


def main():
    from field_locked import bootstrap
    bootstrap()
    from ring_edges import count
    import seam_curvature as sc

    thresholds = sq.load_thresholds(Path("thresholds.json"))
    profiles = json.loads(Path("../G0-FIVE-JUNCTIONS/profiles.json").read_bytes())

    print(f"{'case':10} {'before':>12} {'after':>12}  detail")
    total_before = total_after = 0
    for name, style, seed in CASES:
        folder = ACCEPTED / name
        data = json.loads((folder / "geometry.json").read_bytes())
        style_thresholds = sq.style_thresholds(thresholds, style)
        profile = profiles[style]
        rng = np.random.default_rng([seed, 20261214, ord(style)])

        before_faces = faces_of(data["edges"])
        before_counts = {s: count(f) for s, f in before_faces.items()}
        before_out = {s: c for s, c in before_counts.items() if not 5 <= c <= 8}

        repaired, coordination = sc.coordinate_shared_seams(
            data, style, profile, thresholds, rng)
        after_faces = faces_of(repaired["edges"])
        after_counts = {s: count(f) for s, f in after_faces.items()}
        after_out = {s: c for s, c in after_counts.items() if not 5 <= c <= 8}

        total_before += len(before_out)
        total_after += len(after_out)
        moved = {s: (before_counts[s], after_counts[s]) for s in after_counts
                 if before_counts.get(s) != after_counts[s]}
        print(f"{name:10} {len(before_out):>4} out       {len(after_out):>4} out      "
              f"fixed {coordination['fixed']} unresolved {len(coordination['unresolved'])}")
        if before_out:
            print(f"           before out: {before_out}")
        if after_out:
            print(f"           after  out: {after_out}")
        if moved:
            print(f"           changed: {moved}")
    print(f"total stones out of band: before {total_before} after {total_after}")


if __name__ == "__main__":
    main()
