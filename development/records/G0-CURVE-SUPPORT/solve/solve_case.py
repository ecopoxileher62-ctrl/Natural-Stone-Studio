"""Generic seam-selection solver over any G0 curve case.

Reuses the locked generator's own seam variant library (field_joint.options)
and the independent gate evaluator. Boundary contacts may slide along their
immutable source curve; internal seams are reselected by coordinate descent.

Read-only with respect to the source DXF, the locked generator, grading
thresholds and the locked samples. Every rejected candidate is recorded.
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import ezdxf
import numpy as np
from shapely.geometry import LineString

from probe_shift import (CASE, INPUT, NET, ROOT, collect, count, evaluate,
                         exact_stock_fit, shifted, stone)  # noqa: E402
from field_joint import cost, options  # noqa: E402

LOCKED = ROOT.parent / "G0-FIVE-JUNCTIONS"


def load_case(case_dir, input_dxf):
    g = json.loads((case_dir / "geometry.json").read_bytes())
    origin = np.asarray(g["origin_mm"], dtype=float)
    doc = ezdxf.readfile(input_dxf)
    curves = collect(list(doc.modelspace()))
    return g, origin, curves


def solve(case_dir, input_dxf, moves, focus, sweeps=3, budget=80.0, tag="run"):
    g, origin, curves = load_case(case_dir, input_dxf)
    area = g["width"] * g["height"]
    n = g["stones"]
    profile = json.loads((LOCKED / "profiles.json").read_bytes())["A"]
    rng = np.random.default_rng(g["seed"])

    edges = shifted(g, origin, curves, moves)
    internal = [i for i, e in enumerate(edges)
                if not e.get("source_interval") and len(e["owners"]) == 2]
    candidates = [i for i in internal if focus & set(edges[i]["owners"])]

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
    history = []
    start = time.monotonic()
    for sweep in range(sweeps):
        for j in internal:
            if time.monotonic() - start > budget:
                history.append({"sweep": sweep, "seam": j, "event": "budget_stop"})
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

    for i, e in enumerate(edges):
        e["points"] = chosen[i]
    result = evaluate(edges, area, n)
    out = {
        "case": str(case_dir), "input": str(input_dxf),
        "seed": g["seed"], "moves": {str(k): (list(v) if isinstance(v, (list, tuple, np.ndarray)) else v)
                                     for k, v in moves.items()},
        "focus": sorted(focus), "candidate_seams": candidates,
        "base_score": base_score, "final_score": total_score(),
        "evaluation": result, "history": history,
        "seconds": round(time.monotonic() - start, 3),
    }
    (ROOT / "solve" / f"generic_result_{tag}.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    (ROOT / "solve" / f"generic_edges_{tag}.json").write_text(
        json.dumps(edges, ensure_ascii=False), encoding="utf-8")
    return out


def main():
    case = sys.argv[1]
    tag = sys.argv[2]
    moves_raw = sys.argv[3] if len(sys.argv) > 3 else "{}"
    focus_raw = sys.argv[4] if len(sys.argv) > 4 else "[]"
    input_name = sys.argv[5] if len(sys.argv) > 5 else case.split("_")[0]
    case_dir = ROOT / "work" / "fixtures" / case
    input_dxf = ROOT / "work" / "curve-inputs" / (input_name + ".dxf")
    moves = json.loads(moves_raw)
    moves = {int(k): (v if isinstance(v, (int, float)) else tuple(v))
             for k, v in moves.items()}
    focus = set(int(x) for x in json.loads(focus_raw))
    out = solve(case_dir, input_dxf, moves, focus, tag=tag)
    print(json.dumps(out["evaluation"], ensure_ascii=False))
    print("score", round(out["final_score"], 3), "sec", out["seconds"])


if __name__ == "__main__":
    main()
