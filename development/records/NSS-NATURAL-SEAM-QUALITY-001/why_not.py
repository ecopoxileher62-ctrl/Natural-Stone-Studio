"""Show which constraint kills each bend candidate.

For one failing seam the script enumerates the bumps and prints, for a sample
of them, whether the public curvature gate passes and what the corner cluster
counts of the two owning stones become.  This separates the gate from the
edge budget instead of reporting only the survivors.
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
    case, style, seam_index = sys.argv[1], sys.argv[2], int(sys.argv[3])
    folder = base / case
    data = json.loads((folder / "geometry.json").read_bytes())
    style_thresholds = sq.style_thresholds(thresholds, style)
    before_faces = faces_of(data["edges"])
    before_counts = {s: count(f) for s, f in before_faces.items()}

    edge = data["edges"][seam_index]
    owners = list(edge["owners"])
    metrics = sq.seam_metrics(edge["points"], style_thresholds, style)
    run = metrics["straight_run"]
    print(f"{case} {style} seam {seam_index} owners {owners}")
    print(f"  before counts {[before_counts[s] for s in owners]}")
    print(f"  failures {metrics['failures']} run_len {metrics['straight_run']['length_mm']:.1f} "
          f"limit {metrics['straight_run_limit_mm']:.1f}")
    print(f"  gate limits: bow {style_thresholds.get('bow_ratio_min')}..{style_thresholds.get('bow_ratio_max')}")

    rows = []
    offset = 0.0
    run_len = metrics["straight_run"]["length_mm"]
    while offset <= max(0.0, run_len - 20.0):
        for width in (20.0, 30.0, 40.0, 60.0, 80.0, 100.0, 120.0, 140.0):
            if offset + width > run_len + 1e-6:
                continue
            for sign in (-1.0, 1.0):
                for depth in (3.0, 6.0, 10.0, 16.0, 24.0):
                    filled = bump_at(edge["points"], run, offset, width, sign, depth)
                    if len(filled) == len(edge["points"]):
                        continue
                    m2 = sq.seam_metrics([tuple(v) for v in filled], style_thresholds, style)
                    trial = [dict(e) for e in data["edges"]]
                    trial[seam_index]["points"] = [list(v) for v in filled]
                    after = faces_of(trial)
                    if any(s not in after for s in owners):
                        continue
                    got = [count(after[s]) for s in owners]
                    rows.append((m2["passed"], tuple(m2["failures"]), got,
                                 round(offset, 1), width, sign, depth,
                                 round(m2["straight_run"]["length_mm"], 1),
                                 round(m2["bow"]["bow_ratio"], 4)))
        offset += 10.0

    print(f"  candidates {len(rows)}  gate-pass {sum(1 for r in rows if r[0])}")
    print("  gate failures histogram:")
    hist = {}
    for r in rows:
        hist[r[1]] = hist.get(r[1], 0) + 1
    for k, v in sorted(hist.items(), key=lambda kv: -kv[1])[:8]:
        print(f"     {v:5d}  {k}")
    print("  samples (gate pass first):")
    for r in sorted(rows, key=lambda r: (not r[0], sum(1 for g in r[2] if not 5 <= g <= 8)))[:14]:
        print(f"     pass={r[0]} fails={r[1]} counts={r[2]} off={r[3]} w={r[4]} "
              f"sign={r[5]} d={r[6]} run={r[7]} bow={r[8]}")


if __name__ == "__main__":
    main()
