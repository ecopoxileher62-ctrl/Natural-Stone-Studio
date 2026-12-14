"""Search a bend that keeps every owning stone inside the effective edge band.

The bend is a squared sine bump placed strictly inside one straight segment
of the seam.  A squared sine leaves the straight line tangentially, so the
seam direction does not change at the two points where the bump starts and
ends.  The bump turns the seam into three parts: two straight parts and the
bump, so the longest straight stretch becomes shorter.

The search reports, for every failing seam of a sample, whether a bump exists
that satisfies the public curvature gate while both owning stones keep their
corner cluster count.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, ".")
sys.path.insert(0, "../AB-VISUAL-RESTORE")
sys.path.insert(0, "../G0-FUNCTIONS")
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


def bump_inside_segment(points, index, offset, width, sign, depth, samples=15):
    """Replace part of one straight segment by a squared sine bump."""
    p = [tuple(float(v) for v in pt) for pt in points]
    if index < 0 or index + 1 >= len(p):
        return p
    q0 = np.asarray(p[index], dtype=float)
    q1 = np.asarray(p[index + 1], dtype=float)
    chord = q1 - q0
    length = float(np.linalg.norm(chord))
    if length < 1e-6 or width >= length or offset + width > length:
        return p
    direction = chord / length
    normal = np.array([-direction[1], direction[0]])
    a = q0 + direction * offset
    b = q0 + direction * (offset + width)
    t = np.linspace(0.0, 1.0, samples)
    curve = a + np.outer(t, b - a) + np.outer(sign * depth * np.sin(np.pi * t) ** 2,
                                              normal)
    curve[0] = a
    curve[-1] = b
    new = [tuple(v) for v in curve]
    return p[:index + 1] + new + p[index + 2:]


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
            first = run["start"]
            last = run["end"]
            run_len = metrics["straight_run"]["length_mm"]
            best = []
            for seg in range(first, last):
                p = edge["points"]
                q0 = np.asarray(p[seg], dtype=float)
                q1 = np.asarray(p[seg + 1], dtype=float)
                seg_len = float(np.linalg.norm(q1 - q0))
                if seg_len < 20.0:
                    continue
                offset = 0.0
                while offset + 20.0 <= seg_len:
                    for width in (20.0, 30.0, 40.0, 60.0, 80.0, 100.0, 120.0, 140.0):
                        if offset + width > seg_len:
                            continue
                        for sign in (-1.0, 1.0):
                            for depth in (3.0, 6.0, 10.0, 16.0, 24.0):
                                filled = bump_inside_segment(
                                    edge["points"], seg, offset, width, sign, depth)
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
                                best.append((got == want, got, round(offset, 1),
                                             width, sign, depth, seg))
                    offset += 10.0
            stable = [r for r in best if r[0]]
            print(f"   seam {index} owners {owners} want {want} "
                  f"failures {metrics['failures']}: {len(best)} gate-pass, "
                  f"{len(stable)} keep the count")
            for r in (stable or best)[:4]:
                print("      ", r)


if __name__ == "__main__":
    main()
