"""Search for a bend that removes the straight run without changing edge counts.

For every failing seam the script enumerates candidate arcs (which end of the
run, which side the arc bulges to, how long the arc is, how deep it is) and
reports the ones that satisfy the public curvature gate while both owning
stones keep the corner cluster count they had before.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, ".")
sys.path.insert(0, "../AB-VISUAL-RESTORE")
sys.path.insert(0, "../G0-FIVE-JUNCTIONS")

import numpy as np  # noqa: E402

import seam_quality as sq  # noqa: E402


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


def main(sample, style, seed):
    from field_locked import bootstrap
    bootstrap()
    from ring_edges import count
    import seam_curvature as sc

    folder = Path(sample)
    data = json.loads((folder / "geometry.json").read_bytes())
    thresholds = sq.load_thresholds(Path("thresholds.json"))
    style_thresholds = sq.style_thresholds(thresholds, style)
    profile = json.loads(Path("../G0-FIVE-JUNCTIONS/profiles.json").read_bytes())[style]
    rng = np.random.default_rng([seed, 20261214, ord(style)])

    before_faces = faces_of(data["edges"])
    before_counts = {s: count(f) for s, f in before_faces.items()}

    print(f"== {folder} {style}")
    for index, edge in enumerate(data["edges"]):
        if len(edge["owners"]) != 2:
            continue
        metrics = sq.seam_metrics(edge["points"], style_thresholds, style)
        if metrics["passed"]:
            continue
        owners = list(edge["owners"])
        found = []
        for side in ("start", "end"):
            for sign in (-1.0, 1.0):
                for span in (40.0, 60.0, 80.0, 100.0, 120.0):
                    for strength in (0.3, 0.45, 0.6):
                        p = [tuple(float(v) for v in pt) for pt in edge["points"]]
                        run = metrics["straight_run"]
                        ratio = float(sc.quantiles(profile["sag_quantiles"],
                                                  rng.uniform(.35, .90)))
                        filled = sc._fill_run(p, run, side, sign,
                                              ratio * strength, max_span=span)
                        if len(filled) == len(p):
                            continue
                        m2 = sq.seam_metrics([tuple(v) for v in filled],
                                             style_thresholds, style)
                        if not m2["passed"]:
                            continue
                        trial = [dict(e) for e in data["edges"]]
                        trial[index]["points"] = [list(v) for v in filled]
                        after = faces_of(trial)
                        if any(s not in after for s in owners):
                            continue
                        if any(count(after[s]) != before_counts[s] for s in owners):
                            continue
                        found.append((side, sign, span, strength,
                                      round(m2["bow"]["bow_ratio"], 4),
                                      round(m2["straight_run"]["length_mm"], 1)))
        print(f"   seam {index} owners {owners} failures {metrics['failures']}")
        print(f"      before counts {[before_counts[s] for s in owners]}")
        if not found:
            print("      NO CANDIDATE keeps the edge count")
            for side in ("start", "end"):
                for sign in (-1.0, 1.0):
                    p = [tuple(float(v) for v in pt) for pt in edge["points"]]
                    run = metrics["straight_run"]
                    ratio = float(sc.quantiles(profile["sag_quantiles"],
                                              rng.uniform(.35, .90)))
                    filled = sc._fill_run(p, run, side, sign, ratio * 0.45,
                                          max_span=120.0)
                    if len(filled) == len(p):
                        continue
                    trial = [dict(e) for e in data["edges"]]
                    trial[index]["points"] = [list(v) for v in filled]
                    after = faces_of(trial)
                    got = [count(after[s]) if s in after else None for s in owners]
                    print(f"      probe side={side} sign={sign:+.1f} counts {got}")
        else:
            for f in found[:6]:
                print("      OK", f)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]))
