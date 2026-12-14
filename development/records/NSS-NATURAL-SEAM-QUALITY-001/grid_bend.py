"""Grid search for a bend that keeps both owners' corner cluster counts.

The seam is bent only; no junction moves, no stone is re-allocated.  The
search tries every position of the arc along the straight run, both bulge
directions and a range of arc lengths and depths, and reports the candidates
that satisfy the public curvature gate while neither owning stone gains or
loses a corner cluster.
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


def bend(points, run, offset_mm, span_mm, sign, depth_mm):
    """Replace a stretch of the straight run by one smooth arc."""
    p = [tuple(float(v) for v in pt) for pt in points]
    chain = list(range(run["start"], run["end"] + 1))
    if len(chain) < 2:
        return p
    lengths = []
    for j in range(len(chain) - 1):
        q0 = np.asarray(p[chain[j]], dtype=float)
        q1 = np.asarray(p[chain[j + 1]], dtype=float)
        lengths.append(float(np.linalg.norm(q1 - q0)))
    total = sum(lengths)
    if total <= 1e-9:
        return p
    # Walk the chain to the requested offset and take a stretch of arc_span.
    acc = 0.0
    start_index = None
    for j, seg in enumerate(lengths):
        if acc + seg >= offset_mm:
            start_index = j
            break
        acc += seg
    if start_index is None:
        start_index = len(lengths) - 1
    a = np.asarray(p[chain[start_index]], dtype=float)
    span = 0.0
    end_index = start_index
    while end_index < len(lengths) and span + lengths[end_index] <= span_mm:
        span += lengths[end_index]
        end_index += 1
    if end_index >= len(lengths) or span < 5.0:
        return p
    b = np.asarray(p[chain[end_index]], dtype=float)
    chord = b - a
    length = float(np.linalg.norm(chord))
    if length < 1e-6:
        return p
    normal = np.array([-chord[1], chord[0]]) / length
    samples = 13
    t = np.linspace(0.0, 1.0, samples)
    arc = a + np.outer(t, chord) + np.outer(sign * depth_mm * np.sin(np.pi * t), normal)
    arc[0] = a
    arc[-1] = b
    new = [tuple(v) for v in arc]
    head = p[:chain[start_index]] + new
    tail = [p[chain[k]] for k in range(end_index + 1, len(chain))]
    return head + tail


def main(sample, style, seed, only=None):
    from field_locked import bootstrap
    bootstrap()
    from ring_edges import count

    folder = Path(sample)
    data = json.loads((folder / "geometry.json").read_bytes())
    thresholds = sq.load_thresholds(Path("thresholds.json"))
    style_thresholds = sq.style_thresholds(thresholds, style)
    profile = json.loads(Path("../G0-FIVE-JUNCTIONS/profiles.json").read_bytes())[style]

    before_faces = faces_of(data["edges"])
    before_counts = {s: count(f) for s, f in before_faces.items()}

    print(f"== {folder} {style}")
    summary = {"both_kept": 0, "one_kept": 0, "none": 0}
    for index, edge in enumerate(data["edges"]):
        if len(edge["owners"]) != 2:
            continue
        metrics = sq.seam_metrics(edge["points"], style_thresholds, style)
        if metrics["passed"]:
            continue
        if only is not None and index != only:
            continue
        owners = list(edge["owners"])
        want = [before_counts[s] for s in owners]
        run = metrics["straight_run"]
        run_len = metrics["straight_run"]["length_mm"]
        ratio = float(np.quantile(profile["sag_quantiles"], 0.5))
        both = []
        one = []
        step = 10.0
        offset = 0.0
        while offset <= max(0.0, run_len - 40.0):
            for span in (40.0, 60.0, 80.0, 100.0, 120.0, 140.0):
                if offset + span > run_len + 1e-6:
                    continue
                for sign in (-1.0, 1.0):
                    for depth in (6.0, 10.0, 14.0, 20.0):
                        filled = bend(edge["points"], run, offset, span, sign, depth)
                        if len(filled) == len(edge["points"]):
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
                        got = [count(after[s]) for s in owners]
                        want = [before_counts[s] for s in owners]
                        record = (round(offset, 1), span, sign, depth, got, want,
                                  round(m2["bow"]["bow_ratio"], 4),
                                  round(m2["straight_run"]["length_mm"], 1))
                        in_band = all(5 <= g <= 8 for g in got)
                        if got == want:
                            both.append(record)
                        elif in_band:
                            one.append(record)
            offset += step
        if both:
            summary["both_kept"] += 1
            print(f"   seam {index} owners {owners} want {want}: "
                  f"{len(both)} candidates keep both counts")
            for r in both[:4]:
                print("      BOTH", r)
        elif one:
            summary["one_kept"] += 1
            print(f"   seam {index} owners {owners} want {want}: "
                  f"{len(one)} candidates stay inside the 5-8 band")
            for r in one[:4]:
                print("      ONE ", r)
        else:
            summary["none"] += 1
            print(f"   seam {index} owners {owners} want {want}: NO CANDIDATE")
    print("   summary", summary)


if __name__ == "__main__":
    only = int(sys.argv[4]) if len(sys.argv) > 4 else None
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]), only)
