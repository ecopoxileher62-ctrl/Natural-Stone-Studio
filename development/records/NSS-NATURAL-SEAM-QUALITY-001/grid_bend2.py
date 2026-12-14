"""Search bends that do not change the corner cluster count of the owners.

The script enumerates several bend families along the straight run and reports,
for each candidate, the corner cluster counts of the two owning stones and
which public curvature rules the candidate still fails.  The purpose is to see
whether a bend exists at all that removes the straight run while the two
stones keep the corner budget they had.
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


def run_chain(points, run):
    return list(range(run["start"], run["end"] + 1))


def bulge(points, run, offset, span, sign, depth):
    """A single bulge inside the run; the run keeps its straight parts."""
    p = [tuple(float(v) for v in pt) for pt in points]
    chain = run_chain(p, run)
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
    acc = 0.0
    start_index = None
    for j, seg in enumerate(lengths):
        if acc + seg >= offset:
            start_index = j
            break
        acc += seg
    if start_index is None:
        start_index = len(lengths) - 1
    a = np.asarray(p[chain[start_index]], dtype=float)
    span_done = 0.0
    end_index = start_index
    while end_index < len(lengths) and span_done + lengths[end_index] <= span:
        span_done += lengths[end_index]
        end_index += 1
    if end_index >= len(chain) or span_done < 5.0:
        return p
    b = np.asarray(p[chain[end_index]], dtype=float)
    chord = b - a
    length = float(np.linalg.norm(chord))
    if length < 1e-6:
        return p
    normal = np.array([-chord[1], chord[0]]) / length
    samples = 13
    t = np.linspace(0.0, 1.0, samples)
    arc = a + np.outer(t, chord) + np.outer(sign * depth * np.sin(np.pi * t), normal)
    arc[0] = a
    arc[-1] = b
    head = p[:chain[start_index]] + [tuple(v) for v in arc]
    tail = [p[chain[k]] for k in range(end_index + 1, len(chain))]
    return head + tail


def smooth_run(points, run, sign, depth, samples=17):
    """Replace the whole straight run by one smooth curve.

    The curve leaves the run tangentially at both ends, so it does not add a
    kink at either junction; the curvature is spread over the whole run.
    """
    p = [tuple(float(v) for v in pt) for pt in points]
    chain = run_chain(p, run)
    if len(chain) < 2:
        return p
    a = np.asarray(p[chain[0]], dtype=float)
    b = np.asarray(p[chain[-1]], dtype=float)
    chord = b - a
    length = float(np.linalg.norm(chord))
    if length < 1e-6:
        return p
    normal = np.array([-chord[1], chord[0]]) / length
    t = np.linspace(0.0, 1.0, samples)
    curve = a + np.outer(t, chord) + np.outer(sign * depth * np.sin(np.pi * t), normal)
    curve[0] = a
    curve[-1] = b
    return p[:chain[0]] + [tuple(v) for v in curve] + p[chain[-1] + 1:]


def main(sample, style, seed):
    from field_locked import bootstrap
    bootstrap()
    from ring_edges import count

    folder = Path(sample)
    data = json.loads((folder / "geometry.json").read_bytes())
    thresholds = sq.load_thresholds(Path("thresholds.json"))
    style_thresholds = sq.style_thresholds(thresholds, style)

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
        want = [before_counts[s] for s in owners]
        run = metrics["straight_run"]
        run_len = metrics["straight_run"]["length_mm"]
        stable = []
        in_band = []
        offset = 0.0
        while offset <= max(0.0, run_len - 30.0):
            for span in (30.0, 40.0, 50.0, 60.0, 80.0, 100.0, 120.0, 140.0):
                if offset + span > run_len + 1e-6:
                    continue
                for sign in (-1.0, 1.0):
                    for depth in (4.0, 8.0, 12.0, 16.0, 22.0, 30.0):
                        filled = bulge(edge["points"], run, offset, span, sign, depth)
                        if len(filled) == len(edge["points"]):
                            continue
                        m2 = sq.seam_metrics([tuple(v) for v in filled],
                                             style_thresholds, style)
                        trial = [dict(e) for e in data["edges"]]
                        trial[index]["points"] = [list(v) for v in filled]
                        after = faces_of(trial)
                        if any(s not in after for s in owners):
                            continue
                        got = [count(after[s]) for s in owners]
                        rec = ("bulge", round(offset, 1), span, sign, depth, got,
                               tuple(m2["failures"]))
                        if got == want:
                            stable.append(rec)
                        elif all(5 <= g <= 8 for g in got):
                            in_band.append(rec)
            offset += 10.0
        for sign in (-1.0, 1.0):
            for depth in (4.0, 8.0, 12.0, 16.0, 22.0, 30.0, 40.0):
                filled = smooth_run(edge["points"], run, sign, depth)
                if len(filled) == len(edge["points"]):
                    continue
                m2 = sq.seam_metrics([tuple(v) for v in filled], style_thresholds, style)
                trial = [dict(e) for e in data["edges"]]
                trial[index]["points"] = [list(v) for v in filled]
                after = faces_of(trial)
                if any(s not in after for s in owners):
                    continue
                got = [count(after[s]) for s in owners]
                rec = ("smooth", 0, run_len, sign, depth, got, tuple(m2["failures"]))
                if got == want:
                    stable.append(rec)
                elif all(5 <= g <= 8 for g in got):
                    in_band.append(rec)
        print(f"   seam {index} owners {owners} want {want} failures {metrics['failures']}")
        print(f"      stable {len(stable)}  in-band {len(in_band)}")
        for r in (stable or in_band)[:6]:
            print("      ", r)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]))
