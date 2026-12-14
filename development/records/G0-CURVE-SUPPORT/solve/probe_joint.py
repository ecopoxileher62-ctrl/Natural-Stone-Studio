"""Bounded joint-selection probe: boundary contact 8 plus interior junction 32.

Deterministic grid only. Fixed sample A/bulge/43/38, net 1170x570, second-round
geometry as the single starting point. No threshold, sample or source edit.
"""
from __future__ import annotations

import json
import time

import numpy as np

from probe_shift import ROOT, evaluate, load, shifted

BASE32 = np.array([325.20793035883656, 272.2463320489165])
T8 = [-1.650, -1.645, -1.640]
T23 = -1.6129832715730152
DX = [-80.0, -40.0, 0.0, 40.0, 80.0]
DY = [0.0, 40.0, 80.0, 120.0, 160.0]


def main():
    g, origin, curves = load()
    area = g["width"] * g["height"]
    n = g["stones"]
    rows = []
    start = time.monotonic()
    for t8 in T8:
        for dx in DX:
            for dy in DY:
                if time.monotonic() - start > 80:
                    print("BUDGET_STOP", flush=True)
                    break
                node32 = BASE32 + np.array([dx, dy])
                moves = {8: t8, 23: T23, 32: node32.tolist()}
                try:
                    edges = shifted(g, origin, curves, moves)
                    result = evaluate(edges, area, n)
                except Exception as exc:
                    result = {"error": repr(exc)[:180]}
                rows.append({
                    "t8": round(t8, 6),
                    "node32": [round(float(node32[0]), 3), round(float(node32[1]), 3)],
                    **result,
                })
    (ROOT / "solve" / "probe_joint_result.json").write_text(
        json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print("trials", len(rows), "seconds", round(time.monotonic() - start, 2))
    clean = [r for r in rows if r.get("failures") == [] and r.get("junctions_ok")]
    print("clean", len(clean))
    for r in clean[:20]:
        print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
