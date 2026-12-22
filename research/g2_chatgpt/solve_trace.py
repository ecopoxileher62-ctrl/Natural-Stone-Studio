"""Trace the capacity solve of the frozen scaffold, iteration by iteration.

The scaffold asks for one area per cell and solves for the cell areas.
This probe repeats that solve and reports, for every iteration, the area
error, the topological defect count, whether a trial was accepted and the
spread of the areas that came out, so a solve that keeps none of the
requested spread can be told apart from a solve that never ran.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
LIVE = ROOT / "development/records/G0-LIVE-REGION"
FIVE = ROOT / "development/records/G0-FIVE-JUNCTIONS"
for extra in (LIVE, FIVE, ROOT / "development/records/AB-VISUAL-RESTORE"):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))


def trace(domain, n, seed, profile, deadline):
    """The frozen solve, step by step."""
    from math import sqrt
    from prototype import power_cells, relax_centres
    from field_generator import graph, distribution
    from shapely.geometry import Point

    unit = sqrt(domain.area / n)
    x0, y0, _, _ = domain.bounds
    from shapely.affinity import scale, translate
    normalized = scale(translate(domain, -x0, -y0), 1 / unit, 1 / unit, origin=(0, 0))
    rng = np.random.default_rng(seed)
    xmin, ymin, xmax, ymax = normalized.bounds
    centres = []
    for _ in range(n):
        pool = rng.uniform([xmin, ymin], [xmax, ymax], (256, 2))
        pool = np.array([p for p in pool
                         if normalized.contains(Point(p))])
        if not len(pool):
            raise ValueError("No interior seed candidate")
        if centres:
            distances = ((pool[:, None, :] - np.array(centres)) ** 2).sum(axis=2).min(axis=1)
            centres.append(pool[np.argmax(distances)])
        else:
            centres.append(pool[0])
    centres = np.array(centres)
    centres = relax_centres(centres, weights=np.zeros(n), region=normalized, deadline=deadline)
    weights = np.zeros(n)
    floor = min(1., 2. * 200 ** 2 / unit ** 2)
    # The frozen scaffold draws from the generator before the distribution
    # is read, so the trace has to draw in the same order.
    target = np.interp(np.linspace(.065, .955, n),
                       np.linspace(0, 1, len(profile["area_quantiles"])),
                       profile["area_quantiles"])
    rng.shuffle(target)
    target *= n / target.sum()
    initial = power_cells(centres, weights, normalized)
    target = distribution(initial, profile, rng)
    target = np.maximum(target, floor)
    target *= n / target.sum()

    def defects(polys):
        if any(p.geom_type != "Polygon" or p.interiors for p in polys):
            return n * 10
        _, neighbours = graph(polys)
        degree = np.bincount([i for pair in neighbours.values() for i in pair], minlength=n)
        return int(np.maximum(4 - degree, 0).sum() + np.maximum(degree - 8, 0).sum())

    rows = []
    best = (defects(initial), float("inf"), initial)
    for iteration in range(20):
        cells = power_cells(centres, weights, normalized)
        actual = np.array([p.area for p in cells])
        error = sum((p.area - t) ** 2 for p, t in zip(cells, target))
        whole = all(p.geom_type == "Polygon" and not p.interiors for p in cells)
        defect = defects(cells)
        accepted = False
        step_norm = 0.0
        if whole:
            rank = (defect, error)
            if rank < best[:2]:
                best = (*rank, cells)
            pts, adj = graph(cells)
            jac = np.eye(n) * .0001
            for (a, b), pair in adj.items():
                if len(pair) != 2:
                    continue
                i, j = pair
                conductance = np.linalg.norm(pts[a] - pts[b]) / (2 * np.linalg.norm(centres[i] - centres[j]))
                jac[i, i] += conductance
                jac[j, j] += conductance
                jac[i, j] -= conductance
                jac[j, i] -= conductance
            step = np.linalg.solve(jac, target - actual)
            step_norm = float(np.linalg.norm(step))
            for damping in (1., .5, .25, .125):
                trial = power_cells(centres, weights + damping * step, normalized)
                ok = all(p.geom_type == "Polygon" and not p.interiors for p in trial)
                if ok and min(p.area for p in trial) > .02 and sum((p.area - t) ** 2 for p, t in zip(trial, target)) < error:
                    weights += damping * step
                    accepted = True
                    break
            else:
                break
        rows.append({
            "iteration": iteration,
            "defects": defect,
            "error": round(float(error), 4),
            "cv": round(float(actual.std() / actual.mean()), 4),
            "step_norm": round(step_norm, 4),
            "accepted": accepted,
            "best_defects": best[0],
        })
    return {
        "n": n, "seed": seed,
        "target_cv": round(float(target.std() / target.mean()), 4),
        "initial_cv": round(float(np.array([p.area for p in initial]).std() / np.array([p.area for p in initial]).mean()), 4),
        "best_cv": round(float(np.array([p.area for p in best[2]]).std() / np.array([p.area for p in best[2]]).mean()), 4),
        "iterations": rows,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dxf", type=Path)
    parser.add_argument("--style", default="A")
    parser.add_argument("--counts", type=int, nargs="+", default=[72])
    parser.add_argument("--seeds", type=int, nargs="+", default=[43])
    args = parser.parse_args()
    import ezdxf
    import curve_trial
    from native import collect
    from shapely.affinity import translate

    doc = ezdxf.readfile(args.dxf)
    curves = collect(doc.modelspace())
    original, _ = curve_trial.outline(curves)
    domain = translate(original, *-np.array(original.bounds[:2]))
    profile = json.loads((FIVE / "profiles.json").read_text(encoding="utf8"))[args.style]
    for n in args.counts:
        for seed in args.seeds:
            try:
                row = trace(domain, n, seed, profile, time.monotonic() + 120)
            except Exception as exc:
                row = {"n": n, "seed": seed, "error": f"{type(exc).__name__}: {exc}"}
            print(json.dumps(row, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
