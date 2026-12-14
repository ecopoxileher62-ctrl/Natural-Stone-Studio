"""Joint seam-shape selection on the immutable second-round bulge geometry.

Two bounded stages, both registered in Issue #6 before execution:
  1. slide boundary contact 8 along its own immutable source curve to -1.645;
  2. coordinate descent over the generator's existing seam variant library.

Boundary source DXF, contacts, grading thresholds and locked samples stay
fixed. Every rejected candidate is recorded. No visual algorithm is changed.
"""
from __future__ import annotations

import json
import sys
import time

import numpy as np
from shapely.geometry import LineString

from probe_shift import ROOT, evaluate, load, shifted  # noqa: E402 -- bootstraps
from field_joint import cost, options  # noqa: E402

LOCKED = ROOT.parent / "G0-FIVE-JUNCTIONS"
ORIG_T8 = -1.6653603500650913
ORIG_T23 = -1.6129832715730152
T8 = float(sys.argv[1]) if len(sys.argv) > 1 else -1.645
T23 = float(sys.argv[4]) if len(sys.argv) > 4 else ORIG_T23
SWEEPS = int(sys.argv[2]) if len(sys.argv) > 2 else 3
TAG = sys.argv[3] if len(sys.argv) > 3 else "main"
FOCUS = {3, 10, 11, 17}


def main():
    g, origin, curves = load()
    area = g["width"] * g["height"]
    n = g["stones"]
    profile = json.loads((LOCKED / "profiles.json").read_bytes())["A"]
    rng = np.random.default_rng(g["seed"])

    edges = shifted(g, origin, curves, {8: T8, 23: T23})
    internal = [i for i, e in enumerate(edges)
                if not e.get("source_interval") and len(e["owners"]) == 2]
    candidates = [i for i in internal if FOCUS & set(edges[i]["owners"])]

    variants = {}
    for j in internal:
        variants[j] = [np.asarray(v).tolist() for v in options(
            {"points": edges[j]["points"]}, profile, rng,
            rng.random() < profile["both_sides"],
        )]

    chosen = {i: e["points"] for i, e in enumerate(edges)}

    def stone_lines(stone_id, override=None):
        return [LineString(override[1] if override and k == override[0] else chosen[k])
                for k, e in enumerate(edges) if stone_id in e["owners"]]

    def total_score():
        return sum(cost(stone_lines(i)) for i in range(n))

    def owner_score(j, pts):
        return sum(cost(stone_lines(i, (j, pts))) for i in edges[j]["owners"])

    base_score = total_score()
    print("candidate seams", candidates, "base", round(base_score, 3), flush=True)

    history = []
    start = time.monotonic()
    for sweep in range(SWEEPS):
        for j in internal:
            if time.monotonic() - start > 80:
                print("BUDGET_STOP", flush=True)
                break
            best_value = owner_score(j, chosen[j])
            best_pts = chosen[j]
            for k, pts in enumerate(variants[j]):
                value = owner_score(j, pts)
                history.append({"sweep": sweep, "seam": j, "variant": k,
                                "owner_score": round(float(value), 4)})
                if value < best_value - 1e-9:
                    best_value, best_pts = value, pts
            if best_pts is not chosen[j]:
                chosen[j] = best_pts
                print("accepted", sweep, j, round(best_value, 3), flush=True)

    for i, e in enumerate(edges):
        e["points"] = chosen[i]
    result = evaluate(edges, area, n)
    out = {
        "seed": g["seed"], "t8": T8, "t23": T23,
        "candidate_seams": candidates,
        "base_score": base_score, "final_score": total_score(),
        "evaluation": result, "history": history,
        "seconds": round(time.monotonic() - start, 3),
    }
    (ROOT / "solve" / f"joint_shapes_result_{TAG}.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (ROOT / "solve" / f"joint_shapes_edges_{TAG}.json").write_text(
        json.dumps(edges, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(result, ensure_ascii=False), flush=True)
    print("final score", round(out["final_score"], 3), flush=True)


if __name__ == "__main__":
    main()
