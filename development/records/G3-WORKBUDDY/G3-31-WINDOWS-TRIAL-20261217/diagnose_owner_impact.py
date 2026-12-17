"""Measure what a bent shared seam does to each owner stone.

For the offending seam this reports, per candidate, the owner stones'
effective edge count, hard-failure flag and stock violations before and
after the seam is bent. That identifies whether a bend is blocked by the
5-8 edge gate or by the stock fit.
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "research" / "g2_chatgpt"))
sys.path.insert(0, str(ROOT / "development" / "records" / "G0-LIVE-REGION"))
sys.path.insert(0, str(ROOT / "development" / "records" / "NSS-NATURAL-SEAM-QUALITY-001"))

import numpy as np  # noqa: E402
from shapely.geometry import LineString  # noqa: E402


def main() -> None:
    source, style, seed, count, out = (Path(sys.argv[1]), sys.argv[2],
                                       int(sys.argv[3]), int(sys.argv[4]),
                                       Path(sys.argv[5]))
    out.mkdir(parents=True, exist_ok=True)
    import curve_trial
    import regions
    import seam_curvature
    import seam_quality
    from shared_seam_runtime import thresholds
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

    edges, profile = captured["edges"], captured["profile"]
    rules = thresholds(style)
    rng = np.random.default_rng([seed, 20261214, ord(style)])
    lines = [LineString(e["points"]) for e in edges]
    incident = defaultdict(list)
    for i, e in enumerate(edges):
        for owner in e["owners"]:
            incident[owner].append(i)

    def owner_detail(owner):
        try:
            row = regions.stone([lines[j] for j in incident[owner]])
        except Exception as exc:
            return f"stone_error:{type(exc).__name__}"
        metrics = polygon_metrics(row["face"], row["measure"], {}, net,
                                  regions.exact_stock_fit)
        return (f"edges={row['measure'].effective_edge_count} "
                f"circ={row['measure'].effective_edge_count} "
                f"hard={row['hard']} "
                f"viol={metrics['violations'] or '-'} "
                f"w={row['measure'].effective_width_mm:.0f} "
                f"aspect={row['measure'].aspect_ratio:.2f}")

    for idx, edge in enumerate(edges):
        if len(edge["owners"]) != 2:
            continue
        before = seam_quality.seam_metrics(edge["points"], rules, style)
        if before["passed"]:
            continue
        print(f"=== seam {idx} vertices={before['vertices']} "
              f"failures={before['failures']}")
        print(f"    owner BEFORE: {owner_detail(edge['owners'][0])} | "
              f"{owner_detail(edge['owners'][1])}")
        original = edge["points"]
        candidates = seam_curvature.candidates_for_seam(original, profile, rng, rules)
        seen = 0
        for c in candidates:
            if c["family"] not in ("style_shape", "local_fill"):
                continue
            points = np.array(c["points"], dtype=float, copy=True)
            points[0], points[-1] = original[0], original[-1]
            m = seam_quality.seam_metrics(points, rules, style)
            if not m["passed"]:
                print(f"    {c['family']}: curvature {m['failures']}")
                continue
            lines[idx] = LineString(points)
            print(f"    {c['family']}: curvature OK | owner0 {owner_detail(edge['owners'][0])}"
                  f" | owner1 {owner_detail(edge['owners'][1])}")
            seen += 1
            if seen >= 8:
                break
        break


if __name__ == "__main__":
    main()
