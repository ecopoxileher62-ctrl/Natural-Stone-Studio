"""Test the frozen re-selection fallback on the blocked shared seam.

Calls ``shared_seam_runtime._frozen_reselect`` for every failing seam of the
real managed-source layout and reports whether the frozen generator's own
seam library can repair it.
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
    import seam_quality
    from shared_seam_runtime import thresholds, _frozen_reselect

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

    repaired = 0
    blocked = 0
    for idx, edge in enumerate(edges):
        if len(edge["owners"]) != 2:
            continue
        before = seam_quality.seam_metrics(edge["points"], rules, style)
        if before["passed"]:
            continue
        result = _frozen_reselect(edges, lines, incident, idx, edge, profile,
                                  seed, rules, style, net, {})
        if result is None:
            blocked += 1
            print(f"seam {idx}: NOT REPAIRABLE by the frozen library "
                  f"(failures={before['failures']})")
        else:
            repaired += 1
            after = seam_quality.seam_metrics(result, rules, style)
            print(f"seam {idx}: REPAIRED by the frozen library "
                  f"(before={before['failures']} after={after['failures']})")
    print(f"repaired={repaired} blocked={blocked}")


if __name__ == "__main__":
    main()
