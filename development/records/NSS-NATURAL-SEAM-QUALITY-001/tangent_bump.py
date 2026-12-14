"""Test a tangent continuous bump against the corner cluster counts.

A sine arc leaves the straight run at an angle, so it adds two opposite kinks:
one convex turn for one owner and one concave turn for the other.  A squared
sine bump leaves the run tangentially, so every new turn has the same sign and
can join the corner cluster that already sits at that junction.

The script places such a bump at either end of the straight run, over a range
of widths and depths, and reports the corner cluster counts of both owners.
"""
import json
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


def tangent_bump(points, run, side, sign, width, depth, samples=17):
    """Replace one end of the straight run by a bump that leaves tangentially."""
    p = [tuple(float(v) for v in pt) for pt in points]
    start, end = run["start"], run["end"]
    if end <= start:
        return p
    chain = list(range(start, end + 1)) if side == "start" else list(range(end, start - 1, -1))
    if len(chain) < 2:
        return p
    lengths = []
    for j in range(len(chain) - 1):
        q0 = np.asarray(p[chain[j]], dtype=float)
        q1 = np.asarray(p[chain[j + 1]], dtype=float)
        lengths.append(float(np.linalg.norm(q1 - q0)))
    acc = 0.0
    consumed = 0
    split = None
    for j, seg in enumerate(lengths):
        if acc + seg <= width:
            acc += seg
            consumed = j + 1
            continue
        if acc <= 1e-9:
            factor = width / seg
            split = np.asarray(p[chain[j]], dtype=float) + factor * (
                np.asarray(p[chain[j + 1]], dtype=float) - np.asarray(p[chain[j]], dtype=float))
            consumed = j + 1
        else:
            consumed = j
        break
    if consumed <= 0:
        return p
    if split is not None:
        a = np.asarray(p[chain[0]], dtype=float)
        b = split
        rest = [tuple(split)] + [p[chain[k]] for k in range(consumed, len(chain))]
    else:
        a = np.asarray(p[chain[0]], dtype=float)
        b = np.asarray(p[chain[consumed]], dtype=float)
        rest = [p[chain[k]] for k in range(consumed + 1, len(chain))]
    chord = b - a
    length = float(np.linalg.norm(chord))
    if length < 1e-6:
        return p
    normal = np.array([-chord[1], chord[0]]) / length
    t = np.linspace(0.0, 1.0, samples)
    # Squared sine: the derivative vanishes at both ends, so the bump leaves
    # the straight run in the run's own direction.
    bump = np.sin(np.pi * t) ** 2
    arc = a + np.outer(t, chord) + np.outer(sign * depth * bump, normal)
    arc[0] = a
    arc[-1] = b
    new = [tuple(v) for v in arc]
    if side == "start":
        return p[:start] + new + rest + p[end + 1:]
    return p[:end] + list(reversed(rest)) + list(reversed(new)) + p[end + 1:]


def main():
    from field_locked import bootstrap
    bootstrap()
    from ring_edges import count

    thresholds = sq.load_thresholds(Path("thresholds.json"))
    base = Path(r"D:/02Working software/CHATGPT/碎拼开发工作/_nss_seam_quality/accepted")
    cases = [("local/A43", "A"), ("v2/A43", "A"), ("v2/B43", "B"), ("v2/B44", "B"),
             ("v2/D43", "D"), ("v2/E45", "E")]

    for name, style in cases:
        folder = base / name
        data = json.loads((folder / "geometry.json").read_bytes())
        style_thresholds = sq.style_thresholds(thresholds, style)
        before_faces = faces_of(data["edges"])
        before_counts = {s: count(f) for s, f in before_faces.items()}
        print(f"== {name} {style}")
        for index, edge in enumerate(data["edges"]):
            if len(edge["owners"]) != 2:
                continue
            metrics = sq.seam_metrics(edge["points"], style_thresholds, style)
            if metrics["passed"]:
                continue
            owners = list(edge["owners"])
            want = [before_counts[s] for s in owners]
            found = []
            for side in ("start", "end"):
                for sign in (-1.0, 1.0):
                    for width in (40.0, 60.0, 80.0, 100.0, 120.0):
                        for depth in (4.0, 8.0, 12.0, 16.0, 22.0, 30.0):
                            filled = tangent_bump(edge["points"], metrics["straight_run"],
                                                  side, sign, width, depth)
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
                            rec = (side, sign, width, depth, got, want,
                                   tuple(m2["failures"]))
                            if got == want:
                                found.append(rec)
            print(f"   seam {index} owners {owners} want {want} "
                  f"failures {metrics['failures']}: {len(found)} exact candidates")
            for r in found[:4]:
                print("      ", r)


if __name__ == "__main__":
    main()
