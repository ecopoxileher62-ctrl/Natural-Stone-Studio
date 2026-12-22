"""Probe the partition of one region for several seeds, without the joint search.

The joint search is the expensive part of a generation and it cannot repair
a partition whose node graph is not planar. This probe stops right after
the seam allocation, reports the straight-edge crossings of the resulting
node graph and the stones they break, and costs seconds instead of minutes.

The pipeline is the frozen one. Only the joint selection is replaced, and
only by a function that captures the allocated edges and stops.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from shapely import STRtree
from shapely.geometry import LineString

ROOT = Path(__file__).resolve().parents[2]
LIVE = ROOT / "development/records/G0-LIVE-REGION"


class _Stop(Exception):
    """Raised in place of the joint selection to keep the allocated edges."""

    def __init__(self, edges):
        super().__init__("probe")
        self.edges = edges


def _sys_path():
    for extra in (LIVE, ROOT / "development/records/G0-FIVE-JUNCTIONS",
                  ROOT / "development/records/AB-VISUAL-RESTORE"):
        if str(extra) not in sys.path:
            sys.path.insert(0, str(extra))


def straight_crossings(edges):
    """The crossings of the straight node graph of the allocated layout."""
    node = {}
    for edge in edges:
        points = np.asarray(edge["points"], dtype=float)
        for side, ident in zip((0, -1), edge["nodes"]):
            node.setdefault(ident, points[side])
    segs = [(edge["nodes"][0], edge["nodes"][1],
             LineString([node[edge["nodes"][0]], node[edge["nodes"][1]]]),
             list(edge["owners"])) for edge in edges]
    tree = STRtree([seg[2] for seg in segs])
    out = []
    for index, (a, b, line, owners) in enumerate(segs):
        for other in tree.query(line, predicate="intersects"):
            if other <= index:
                continue
            aa, bb, second, owners2 = segs[other]
            if set((a, b)) & set((aa, bb)):
                continue
            hit = line.intersection(second)
            if hit.geom_type != "Point":
                out.append({"a": index, "b": int(other), "owners": owners,
                            "owners2": owners2, "kind": "overlap"})
                continue
            if any(np.allclose(hit.coords[0], node[ident])
                   for ident in (a, b, aa, bb)):
                continue
            out.append({"a": index, "b": int(other), "owners": owners,
                        "owners2": owners2, "kind": "cross",
                        "at": [round(float(v), 2) for v in hit.coords[0]]})
    return out


def probe(folder: Path, seed: int, style: str = "A", net=(1800.0, 1200.0)):
    """Run the frozen pipeline up to the seam allocation and report it."""
    _sys_path()
    sys.path.insert(0, str(LIVE))
    import curve_trial
    import regions
    from g0_execution_plan import _load_style_cases
    from stone_limit_generation import apply_limits

    request = json.loads((folder / "request.json").read_bytes())
    request["seed"] = seed
    (folder / "request.json").write_text(json.dumps(request), encoding="utf8")
    length, width = sorted(request["size"], reverse=True)
    x, y, count = _load_style_cases()[style]
    area = request["area"]
    plan = dict(net_stock_mm=[length, width], boundary_area_mm2=area,
                piece_count=round(area * count / (x * y)))
    apply_limits(plan, dict(maximum_length_mm=length, maximum_width_mm=width))
    limits = folder / "limits.json"
    limits.write_text(json.dumps(plan["stone_limits"]))
    out = folder.parent / (folder.name + ".probe")
    if out.exists():
        for item in out.iterdir():
            item.unlink()
    out.mkdir(exist_ok=True)

    captured = {}

    def stop(edges, adj, curves, origin, profile, seed_, unit, net_, n, deadline):
        captured["edges"] = [dict(edge) for edge in edges]
        raise _Stop(captured["edges"])

    from unittest.mock import patch
    with patch.object(curve_trial, "joint_selection", stop):
        try:
            curve_trial.generate(folder / "source.dxf", style, seed, plan["piece_count"],
                                 tuple(plan["generation_net_mm"]), out)
        except _Stop:
            pass
        except Exception as exc:  # the pipeline itself failed
            return {"seed": seed, "error": repr(exc)}
    edges = captured["edges"]
    crossings = straight_crossings(edges)
    return {"seed": seed, "edges": len(edges), "crossings": crossings}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--style", default="A")
    args = parser.parse_args()
    for seed in args.seeds:
        started = time.monotonic()
        result = probe(args.folder, seed, args.style)
        result["seconds"] = round(time.monotonic() - started, 2)
        print(json.dumps(result, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
