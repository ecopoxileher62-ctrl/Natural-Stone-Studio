"""Test the frozen generator's own seam variant library on the blocked seam.

``joint_select.reselect_seams`` re-selects seam shapes from the generator's
own ``field_joint.options`` library and scores them with the generator's own
``field_joint.cost``. This script asks that library for the variants of the
blocked seam and measures, per variant, the seam curvature gate and both
owner stones.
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
    source, style, seed, count = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    net = (float(sys.argv[6]), float(sys.argv[7])) if len(sys.argv) > 7 else (1170.0, 570.0)
    out = Path(sys.argv[5])
    out.mkdir(parents=True, exist_ok=True)

    import curve_trial
    import regions
    import seam_quality
    from field_joint import cost, options
    from shared_seam_runtime import thresholds
    from stone_limit_generation import polygon_metrics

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
    lines = [LineString(e["points"]) for e in edges]
    incident = defaultdict(list)
    for i, e in enumerate(edges):
        for owner in e["owners"]:
            incident[owner].append(i)

    def owners_state(edge):
        states = []
        for owner in edge["owners"]:
            try:
                row = regions.stone([lines[j] for j in incident[owner]])
            except Exception as exc:
                states.append(f"err:{type(exc).__name__}")
                continue
            if row["hard"]:
                states.append(f"hard:edges{row['measure'].effective_edge_count}")
                continue
            metrics = polygon_metrics(row["face"], row["measure"], {}, net,
                                      regions.exact_stock_fit)
            states.append("ok" if not metrics["violations"]
                          else f"viol:{metrics['violations']}")
        return states

    for idx, edge in enumerate(edges):
        if len(edge["owners"]) != 2:
            continue
        before = seam_quality.seam_metrics(edge["points"], rules, style)
        if before["passed"]:
            continue
        print(f"=== seam {idx} verts={before['vertices']} failures={before['failures']} "
              f"owners_before={owners_state(edge)}")
        rng = np.random.default_rng(seed)
        variants = options({"points": edge["points"]}, profile, rng,
                            rng.random() < profile["both_sides"])
        print(f"    field_joint.options produced {len(variants)} variants")
        winners = 0
        for number, variant in enumerate(variants):
            points = np.asarray(variant, dtype=float).copy()
            points[0], points[-1] = edge["points"][0], edge["points"][-1]
            m = seam_quality.seam_metrics(points.tolist(), rules, style)
            if not m["passed"]:
                continue
            lines[idx] = LineString(points.tolist())
            states = owners_state(edge)
            if all(s == "ok" for s in states):
                winners += 1
                if winners <= 3:
                    print(f"    WIN variant {number}: owners={states} "
                          f"bow={m['bow']['bow_ratio']:.5f}")
        print(f"    both-owners-valid variants: {winners}/{len(variants)}")


if __name__ == "__main__":
    main()
