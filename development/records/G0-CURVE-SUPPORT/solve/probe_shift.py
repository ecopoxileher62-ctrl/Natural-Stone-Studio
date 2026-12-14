"""Bounded feasibility probe: shift boundary contacts on the immutable source curve.

Read-only with respect to the source DXF and the locked generator. It mutates only
an in-memory copy of the second-round bulge geometry, then re-evaluates both
effective-edge counts and the full independent gates. No threshold is changed.
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import ezdxf
from shapely.geometry import LineString
from shapely import union_all

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT.parent / "G0-LIVE-REGION"
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(ROOT.parent / "AB-VISUAL-RESTORE"))
sys.path.insert(0, str(ROOT.parent / "G0-FIVE-JUNCTIONS"))
sys.path.insert(0, str(ROOT.parent / "G0-BOUNDARY-PROTOTYPE"))

from five import audit  # noqa: E402 -- bootstraps locked source
from field_limits import stone  # noqa: E402
from field_sample import exact_stock_fit  # noqa: E402
from ring_edges import count  # noqa: E402
from native import collect, FINE  # noqa: E402

CASE = ROOT / "work" / "corrected" / "bulge"
INPUT = ROOT / "work" / "curve-inputs" / "bulge.dxf"
NET = (1170.0, 570.0)


def load():
    g = json.loads((CASE / "geometry.json").read_bytes())
    origin = np.asarray(g["origin_mm"], dtype=float)
    doc = ezdxf.readfile(INPUT)
    curves = collect(list(doc.modelspace()))
    return g, origin, curves


def shifted(g, origin, curves, moves, taper=6):
    """Return a deep-copied edge list after deterministic contact shifts."""
    edges = json.loads(json.dumps(g["edges"]))
    adj = {}
    for e in edges:
        adj.setdefault(tuple(e["nodes"]), []).append(e)

    targets = {}
    for node, move in moves.items():
        if isinstance(move, (tuple, list, np.ndarray)):
            targets[node] = (None, None, np.asarray(move, dtype=float))
            continue
        span_index = next(
            e["source_interval"][0]
            for e in edges
            if node in e["nodes"] and e.get("source_interval")
        )
        span = curves[span_index]
        if not span.lo <= move <= span.hi:
            raise ValueError("parameter outside source span")
        targets[node] = (span_index, float(move), np.asarray(span.at(move)) - origin)

    # Change every incident edge endpoint to the same shared coordinate first.
    for e in edges:
        pts = [np.asarray(p) for p in e["points"]]
        for side, node in enumerate(e["nodes"]):
            if node in targets:
                pts[0 if side == 0 else -1] = targets[node][2].copy()
        e["points"] = [p.tolist() for p in pts]

    # Resample boundary interiors on the immutable source, but keep the exact
    # shared endpoints produced by project()/bind() rather than recomputing them.
    for e in edges:
        ref = e.get("source_interval")
        if not ref:
            continue
        moved = [side for side, node in enumerate(e["nodes"]) if node in targets]
        if not moved:
            continue
        span = curves[ref[0]]
        a, b = ref[1], ref[2]
        for side in moved:
            value = list(ref)
            value[1 + side] = float(targets[e["nodes"][side]][1])
            ref = value
        e["source_interval"] = ref
        a, b = ref[1], ref[2]
        ts = span.samples(a, b, FINE)
        pts = [np.asarray(span.at(t)) - origin for t in ts]
        pts[0] = np.asarray(e["points"][0])
        pts[-1] = np.asarray(e["points"][-1])
        e["points"] = [p.tolist() for p in pts]

    # Soften only the first/last few seam samples toward the moved contact.
    for e in edges:
        if e.get("source_interval"):
            continue
        pts = [np.asarray(p) for p in e["points"]]
        touched = False
        for side, node in enumerate(e["nodes"]):
            if node not in targets:
                continue
            touched = True
            target = targets[node][2]
            endpoint = pts[0] if side == 0 else pts[-1]
            delta = target - endpoint
            idx = list(range(taper)) if side == 0 else list(range(len(pts) - taper, len(pts)))
            for step, k in enumerate(idx):
                weight = (taper - step) / taper if side == 0 else (step + 1) / taper
                pts[k] = pts[k] + delta * weight
            pts[0 if side == 0 else -1] = target.copy()
        if touched:
            e["points"] = [p.tolist() for p in pts]
    return edges


def evaluate(edges, domain_area, n):
    lines = [LineString(e["points"]) for e in edges]
    owners = [e["owners"] for e in edges]
    adj = {tuple(e["nodes"]): e["owners"] for e in edges}
    counts = {}
    failures = []
    for i in range(n):
        own = [l for l, o in zip(lines, owners) if i in o]
        state = stone(own)
        f, m = state["face"], state["measure"]
        c1, c2 = count(f), m.effective_edge_count
        counts[i] = (c1, c2)
        fit = exact_stock_fit(list(f.exterior.coords)[:-1], *NET, tolerance=0)
        if state["hard"] or not fit.fits or max(c1, c2) > 8:
            failures.append((i, c1, c2, bool(fit.fits)))
    unit = math.sqrt(domain_area / n)
    junc = audit(lines, unit)
    union = union_all([s["face"] for s in (stone([l for l, o in zip(lines, owners) if i in o]) for i in range(n))])
    s10 = counts.get(10)
    return {
        "stone10": s10,
        "max_count": max(max(v) for v in counts.values()),
        "over8": sorted(i for i, v in counts.items() if max(v) > 8),
        "failures": failures,
        "junctions_ok": bool(junc["ok"]),
        "near": len(junc.get("near", [])),
        "cross": len(junc.get("intersections", [])),
        "union_area": float(union.area),
    }


def main():
    g, origin, curves = load()
    n = g["stones"]
    domain_area = g["width"] * g["height"]
    print("baseline", evaluate([LineString(e["points"]) for e in []], 1, 1) if False else "skip")
    # Baseline from stored edges
    print("stored", evaluate(g["edges"], domain_area, n)["stone10"])

    results = []
    # node 8 currently t=-1.665360; node 23 currently t=-1.612983.
    # Two shallow bends sit near t=-1.6437 and t=-1.6407; one near t=-1.6207.
    candidates_8 = [-1.6653603500650913, -1.650, -1.645, -1.641, -1.6395, -1.638, -1.635, -1.632, -1.631]
    candidates_23 = [-1.6129832715730152, -1.616, -1.619, -1.6205, -1.622, -1.625, -1.628]
    start = time.monotonic()
    for t8 in candidates_8:
        for t23 in candidates_23:
            if time.monotonic() - start > 80:
                print("BUDGET_STOP")
                break
            try:
                edges = shifted(g, origin, curves, {8: t8, 23: t23})
                r = evaluate(edges, domain_area, n)
            except Exception as exc:
                r = {"error": repr(exc)[:160]}
            row = {"t8": round(t8, 6), "t23": round(t23, 6), **r}
            results.append(row)
            print(json.dumps(row, ensure_ascii=False), flush=True)
    (ROOT / "solve" / "probe_shift_result.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
