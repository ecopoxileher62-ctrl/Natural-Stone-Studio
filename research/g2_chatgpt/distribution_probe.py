"""Where the stone size distribution is lost, step by step.

The partition asks the frozen G0 generator for a layout and the frozen
generator answers with a capacity solve. The layout optimiser then moves
the nodes, the seam allocation shapes the seams, and the faces come out
of that network. This probe measures the size spread after each of those
steps, and repeats the run with the optimiser switched off, so a loss can
be pinned to one step instead of guessed at.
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


def spread(areas) -> float:
    values = np.asarray(areas, dtype=float)
    return float(values.std() / values.mean())


def run(domain, n, seed, profile, deadline, optimise: bool):
    """The whole frozen layout path, with the spread after every step."""
    import curve_trial
    import regions
    from slide import optimize as slide_optimize

    cells, unit = regions.scaffold(domain, n, seed, profile, deadline)
    after_scaffold = [cell.area for cell in cells]
    pts, adj, areas = regions.extract(cells, domain, n)
    after_extract = list(areas)
    w, h = domain.bounds[2:]
    if optimise:
        pts = slide_optimize(pts, adj, w, h, n, unit, areas / unit ** 2,
                             0.45, (1800.0, 1200.0), domain)
    lines = regions.allocate(pts, adj, profile["style_key"] if "style_key" in profile else "A",
                             seed, profile, unit, (1800.0, 1200.0),
                             time.monotonic() + 300, None)
    from shapely.geometry import LineString
    from shapely.ops import polygonize_full
    polys, _, _, _ = polygonize_full([LineString(line.coords) for line in lines])
    after_allocate = [poly.area for poly in polys.geoms]
    return {
        "n": n,
        "optimise": optimise,
        "cv_scaffold": spread(after_scaffold),
        "cv_extract": spread(after_extract),
        "cv_allocate": spread(after_allocate),
        "cv_target": float(np.std(np.array([a for a in after_scaffold])) / np.mean(after_scaffold)),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dxf", type=Path)
    parser.add_argument("--style", default="A")
    parser.add_argument("--counts", type=int, nargs="+", default=[72])
    parser.add_argument("--seed", type=int, default=43)
    args = parser.parse_args()
    import ezdxf
    import curve_trial
    from native import collect
    from shapely.affinity import translate

    doc = ezdxf.readfile(args.dxf)
    curves = collect(doc.modelspace())
    original, _ = curve_trial.outline(curves)
    domain = translate(original, *-np.array(original.bounds[:2]))
    profiles = json.loads((FIVE / "profiles.json").read_text(encoding="utf8"))
    profile = dict(profiles[args.style])
    profile["style_key"] = args.style
    for n in args.counts:
        for optimise in (True, False):
            started = time.monotonic()
            try:
                row = run(domain, n, args.seed, profile, time.monotonic() + 120, optimise)
            except Exception as exc:
                row = {"n": n, "optimise": optimise,
                       "error": f"{type(exc).__name__}: {exc}"}
            row["seconds"] = round(time.monotonic() - started, 1)
            print(json.dumps(row, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
