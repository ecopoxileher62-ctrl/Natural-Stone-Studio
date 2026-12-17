"""Test whether the mirrored bow direction resolves the shared seam.

The shared-seam coordinator tries one bow direction only: ``natural_seam``
offsets the seam towards the left normal of a->b. A shared seam bounds two
stones, so the two directions have opposite effects on the two owners. This
script measures both directions for the offending seam and reports the
owner validity of each.
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "research" / "g2_chatgpt"))
sys.path.insert(0, str(ROOT / "development" / "records" / "G0-LIVE-REGION"))
sys.path.insert(0, str(ROOT / "development" / "records" / "NSS-NATURAL-SEAM-QUALITY-001"))

import numpy as np  # noqa: E402
from shapely.geometry import LineString  # noqa: E402


def main() -> None:
    source = Path(sys.argv[1])
    style = sys.argv[2]
    seed = int(sys.argv[3])
    count = int(sys.argv[4])
    out = Path(sys.argv[5])
    out.mkdir(parents=True, exist_ok=True)

    import curve_trial
    import regions
    import seam_curvature
    import seam_quality
    from shared_seam_runtime import thresholds, redistributed
    from stone_limit_generation import polygon_metrics

    net = (float(sys.argv[6]), float(sys.argv[7])) if len(sys.argv) > 7 else (1170.0, 570.0)
    captured = {}
    original_selection = curve_trial.joint_selection

    def select(edges, adj, curves, origin, profile, s, unit, net_, n, deadline):
        result = original_selection(edges, adj, curves, origin, profile, s, unit, net_, n, deadline)
        captured.update(edges=result["edges"], adj=adj, profile=profile)
        return result

    curve_trial.joint_selection = select
    try:
        curve_trial.generate(source, style, seed, count, net, out / "gen")
    except Exception:
        pass
    finally:
        curve_trial.joint_selection = original_selection

    edges = captured["edges"]
    adj = captured["adj"]
    profile = captured["profile"]
    rules = thresholds(style)
    rng = np.random.default_rng([seed, 20261214, ord(style)])

    lines = [LineString(e["points"]) for e in edges]
    incident = defaultdict(list)
    for i, e in enumerate(edges):
        for owner in e["owners"]:
            incident[owner].append(i)

    limits = {}

    def owner_state(owner, lines):
        try:
            row = regions.stone([lines[j] for j in incident[owner]])
        except Exception as exc:
            return {"ok": False, "why": f"stone_error:{type(exc).__name__}"}
        if row["hard"]:
            return {"ok": False, "why": "hard_failure",
                    "edges": row["measure"].effective_edge_count}
        metrics = polygon_metrics(row["face"], row["measure"], limits, net,
                                  regions.exact_stock_fit)
        if metrics["violations"]:
            return {"ok": False, "why": "violations",
                    "violations": metrics["violations"]}
        return {"ok": True, "why": "valid"}

    def mirror(points):
        """The same seam shape bowed towards the other stone."""
        xy = np.asarray(points, dtype=float)
        chord = xy[-1] - xy[0]
        length = float(np.linalg.norm(chord))
        if length <= 1e-9:
            return xy
        normal = np.array([-chord[1], chord[0]]) / length
        offsets = (xy - xy[0]) @ normal
        return xy - 2.0 * np.outer(offsets, normal)

    print(f"edges={len(edges)} style={style} seed={seed} count={count}")
    for idx, edge in enumerate(edges):
        if len(edge["owners"]) != 2:
            continue
        before = seam_quality.seam_metrics(edge["points"], rules, style)
        if before["passed"]:
            continue
        print()
        print(f"=== seam {idx} at {edge['points'][0]} failures={before['failures']} "
              f"run={before['straight_run']['length_mm']:.1f} "
              f"limit={before['straight_run_limit_mm']:.1f} "
              f"bow={before['bow']['bow_mm']:.3f} verts={before['vertices']}")
        original = edge["points"]
        candidates = seam_curvature.candidates_for_seam(original, profile, rng, rules)
        ladder = [{"points": c["points"], "family": c["family"]} for c in candidates]
        ladder += [{"points": c["points"], "family": "mirror:" + c["family"]}
                   for c in candidates]
        rows = []
        for order, item in enumerate(ladder):
            points = np.array(item["points"], dtype=float, copy=True)
            if item["family"].startswith("mirror:"):
                points = mirror(points)
            points[0], points[-1] = original[0], original[-1]
            m = seam_quality.seam_metrics(points, rules, style)
            if not m["passed"]:
                rows.append((order, item["family"], "curvature:" + ",".join(m["failures"]), None))
                continue
            lines[idx] = LineString(points)
            states = [owner_state(o, lines) for o in edge["owners"]]
            verdict = ("owner:" + ",".join(
                s["why"] + (":" + ",".join(s.get("violations") or []) if s.get("violations") else "")
                for s in states))
            rows.append((order, item["family"], verdict, m["failures"]))
        winners = [r for r in rows if r[2] == "owner:valid,valid"]
        print(f"  candidates evaluated: {len(rows)}; both-owners-valid: {len(winners)}")
        for row in winners[:8]:
            print(f"    WIN order={row[0]} family={row[1]}")
        for row in rows[:6]:
            print(f"    try order={row[0]} family={row[1]} -> {row[2]}")


if __name__ == "__main__":
    main()
