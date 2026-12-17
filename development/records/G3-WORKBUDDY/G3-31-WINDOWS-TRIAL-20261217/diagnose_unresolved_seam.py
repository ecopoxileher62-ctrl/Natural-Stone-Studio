"""Diagnose the unresolved shared seam in the managed-source generation.

Reproduces the desktop real-generation flow up to the shared-seam
coordinator, then reports for the offending seam how every candidate
family behaves. This is a bounded diagnostic with one input and no
seed scan.
"""
from __future__ import annotations

from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "research" / "g2_chatgpt"))
sys.path.insert(0, str(ROOT / "development" / "records" / "G0-LIVE-REGION"))

from shapely.geometry import LineString  # noqa: E402

import numpy as np  # noqa: E402


def main() -> None:
    source = Path(sys.argv[1])
    style = sys.argv[2] if len(sys.argv) > 2 else "B"
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 44
    net = (float(sys.argv[6]), float(sys.argv[7])) if len(sys.argv) > 7 else (1170.0, 570.0)

    sys.path.insert(0, str(ROOT / "development" / "records" / "G0-LIVE-REGION"))
    import curve_trial
    import regions
    from field_sample import GRADER
    from shared_seam_runtime import thresholds, redistributed
    from stone_limit_generation import polygon_metrics

    out = Path(sys.argv[4]) if len(sys.argv) > 4 else ROOT / "tmp-diag"
    out.mkdir(parents=True, exist_ok=True)

    original_selection = curve_trial.joint_selection
    captured = {}

    def select(edges, adj, curves, origin, profile, s, unit, net_, n, deadline):
        result = original_selection(edges, adj, curves, origin, profile, s, unit, net_, n, deadline)
        captured["edges"] = result["edges"]
        captured["adj"] = adj
        captured["curves"] = curves
        captured["origin"] = origin
        captured["profile"] = profile
        captured["unit"] = unit
        captured["net"] = net_
        captured["n"] = n
        return result

    curve_trial.joint_selection = select
    try:
        curve_trial.generate(Path(source), style, seed, int(sys.argv[5]) if len(sys.argv)>5 else 28, net, Path(out) / "gen")
    except Exception as exc:
        import traceback
        print("generation failed:", type(exc).__name__, str(exc)[:300])
        traceback.print_exc()
    finally:
        curve_trial.joint_selection = original_selection

    edges = captured.get("edges")
    if not edges:
        print("no edges captured")
        return
    adj = captured["adj"]
    rules = thresholds(style)
    profile = captured["profile"]
    rng = np.random.default_rng([seed, 20261214, ord(style)])

    import seam_curvature
    import seam_quality

    print(f"edges={len(edges)} style={style} seed={seed}")
    offenders = []
    for idx, edge in enumerate(edges):
        if len(edge["owners"]) != 2:
            continue
        m = seam_quality.seam_metrics(edge["points"], rules, style)
        if not m["passed"]:
            offenders.append((idx, edge, m))
    print(f"offending seams before coordination: {len(offenders)}")
    for idx, edge, m in offenders[:5]:
        print(f"  seam {idx} at {edge['points'][0]} failures={m['failures']} "
              f"run={m['straight_run']['length_mm']:.1f} limit={m['straight_run_limit_mm']:.1f} "
              f"bow={m['bow']['bow_mm']:.3f} bow_ratio={m['bow']['bow_ratio']:.5f} "
              f"chord={m['bow']['chord_mm']:.1f} verts={m['vertices']}")

    # Evaluate the first offender in depth.
    if not offenders:
        return
    idx, edge, before = offenders[0]
    original = edge["points"]
    lines = [LineString(e["points"]) for e in edges]
    incident = {}
    for i, e in enumerate(edges):
        for owner in e["owners"]:
            incident.setdefault(owner, []).append(i)

    limits = {}

    def valid_owner(owner):
        try:
            row = regions.stone([lines[j] for j in incident[owner]])
            return not row["hard"] and not polygon_metrics(
                row["face"], row["measure"], limits, net, regions.exact_stock_fit
            )["violations"]
        except Exception as exc:
            return f"error:{type(exc).__name__}"

    print()
    print(f"--- seam {idx} candidate ladder ---")
    candidates = seam_curvature.candidates_for_seam(original, profile, rng, rules)
    print(f"candidates_for_seam produced {len(candidates)} candidates")
    families = {}
    for c in candidates:
        families[c["family"]] = families.get(c["family"], 0) + 1
    print(f"families: {families}")

    ladder = list(redistributed(original, before["straight_run"]))
    ladder += [{"points": c["points"], "family": "fallback:" + c["family"]}
               for c in candidates[:20]]
    ladder += [{"points": c["points"], "family": "fallback:" + c["family"]}
               for c in candidates[-6:]]

    tried_indices = list(range(20)) + list(range(len(candidates) - 6, len(candidates)))
    untried_indices = [i for i in range(len(candidates)) if i not in tried_indices]
    print(f"tried candidate indices: first20 + last6; untried: {untried_indices}")

    def evaluate(items, label):
        cur_fail = 0
        own_fail = 0
        passed = []
        for order, item in enumerate(items):
            points = np.array(item["points"], dtype=float, copy=True)
            points[0], points[-1] = original[0], original[-1]
            m = seam_quality.seam_metrics(points, rules, style)
            if not m["passed"]:
                cur_fail += 1
                continue
            lines[idx] = LineString(points)
            if lines[idx].is_simple:
                oks = [valid_owner(o) for o in edge["owners"]]
                if all(o is True for o in oks):
                    passed.append((order, item.get("family")))
                    continue
            own_fail += 1
        print(f"{label}: curvature_rejected={cur_fail} owner_rejected={own_fail} "
              f"passed={len(passed)}")
        for order, family in passed[:6]:
            print(f"    PASS order={order} family={family}")
        return passed

    evaluate(ladder, "current ladder")
    untried = [{"points": candidates[i]["points"], "family": "UNTRIED:" + candidates[i]["family"]}
               for i in untried_indices]
    evaluate(untried, "untried slice")
    evaluate([{"points": c["points"], "family": "ALL:" + c["family"]} for c in candidates],
             "all candidates")


if __name__ == "__main__":
    main()
