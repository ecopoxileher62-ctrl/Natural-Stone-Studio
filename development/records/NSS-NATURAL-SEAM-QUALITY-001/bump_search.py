"""Search a bend that keeps every owning stone inside the effective edge band.

The bend is a squared sine bump: it leaves the straight run tangentially at
both ends, so it adds no kink at either junction.  Its width and its position
along the run decide which corner cluster of each owning stone it joins.  A
bump that joins a cluster which still has room inside the 140 mm merge window
does not give the stone a new edge.

The script reports, for every failing seam of a sample, whether such a bump
exists and how many stones stay out of the 5-8 band after it.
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


def bump_at(points, run, offset, width, sign, depth, samples=15):
    """Replace a stretch of the straight run by a squared sine bump.

    The bump leaves the run tangentially at both ends, so the seam direction
    does not change at either junction of the replaced stretch.
    """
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
    # Locate the start of the bump.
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
    # Walk the wanted width.
    span = 0.0
    end_index = start_index
    while end_index < len(lengths) and span + lengths[end_index] <= width:
        span += lengths[end_index]
        end_index += 1
    if end_index >= len(chain) or span < 5.0:
        return p
    b = np.asarray(p[chain[end_index]], dtype=float)
    chord = b - a
    length = float(np.linalg.norm(chord))
    if length < 1e-6:
        return p
    normal = np.array([-chord[1], chord[0]]) / length
    t = np.linspace(0.0, 1.0, samples)
    curve = a + np.outer(t, chord) + np.outer(sign * depth * np.sin(np.pi * t) ** 2,
                                              normal)
    curve[0] = a
    curve[-1] = b
    new = [tuple(v) for v in curve]
    return (p[:chain[start_index]] + new +
            [p[chain[k]] for k in range(end_index + 1, len(chain))])


def main():
    from field_locked import bootstrap
    bootstrap()
    from ring_edges import count

    thresholds = sq.load_thresholds(Path("thresholds.json"))
    base = Path(r"D:/02Working software/CHATGPT/碎拼开发工作/_nss_seam_quality/accepted")
    cases = [("local/A43", "A"), ("v2/B44", "B"), ("v2/D43", "D"), ("v2/E45", "E")]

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
            run = metrics["straight_run"]
            run_len = metrics["straight_run"]["length_mm"]
            best = []
            offset = 0.0
            while offset <= max(0.0, run_len - 20.0):
                for width in (20.0, 30.0, 40.0, 50.0, 60.0, 80.0, 100.0, 120.0, 140.0):
                    if offset + width > run_len + 1e-6:
                        continue
                    for sign in (-1.0, 1.0):
                        for depth in (3.0, 6.0, 10.0, 14.0, 20.0, 28.0):
                            filled = bump_at(edge["points"], run, offset, width,
                                             sign, depth)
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
                            out_of_band = sum(1 for g in got if not 5 <= g <= 8)
                            best.append((out_of_band, got == want, got,
                                         round(offset, 1), width, sign, depth))
                offset += 5.0
            best.sort(key=lambda r: (r[0], 0 if r[1] else 1))
            print(f"   seam {index} owners {owners} want {want}: {len(best)} candidates")
            for r in best[:5]:
                print("      ", r)


if __name__ == "__main__":
    main()
