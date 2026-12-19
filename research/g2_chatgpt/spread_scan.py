"""How many fields keep the size spread the style profile asked for.

The layout asks for one area per stone and the generator answers with a
capacity solve. This probe compares the spread that came out with the
spread that was asked for, region by region, so a field that quietly lost
its size distribution is visible instead of looking like a uniform paving.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
RECORDS = ROOT / "development/records"
for extra in (RECORDS / "G0-LIVE-REGION", RECORDS / "G0-FIVE-JUNCTIONS",
              RECORDS / "AB-VISUAL-RESTORE", RECORDS / "G0-BOUNDARY-PROTOTYPE"):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))


def asked_spread(profile, n, unit):
    """The spread the profile asks for, after the minimum width floor."""
    floor = min(1.0, 2.0 * 200.0 ** 2 / unit ** 2)
    quantiles = np.array(profile["area_quantiles"])
    target = np.interp(np.linspace(.065, .955, n),
                       np.linspace(0, 1, len(quantiles)), quantiles)
    target = np.maximum(target, floor)
    target *= n / target.sum()
    return target


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path, help="folder of region folders")
    parser.add_argument("--style", default="A")
    parser.add_argument("--seed", type=int, default=44)
    parser.add_argument("--count", type=int, default=0,
                        help="piece count when the request does not carry one")
    args = parser.parse_args()
    import ezdxf
    import curve_trial
    from native import collect
    from prototype import scaffold
    from shapely.affinity import translate

    profile = json.loads((RECORDS / "G0-FIVE-JUNCTIONS" / "profiles.json")
                         .read_text(encoding="utf8"))[args.style]
    lost = 0
    total = 0
    for path in sorted(args.folder.iterdir()):
        source = path / "source.dxf"
        if not source.is_file():
            continue
        request = path / "request.json"
        info = json.loads(request.read_text(encoding="utf8")) if request.is_file() else {}
        doc = ezdxf.readfile(source)
        curves = collect(doc.modelspace())
        original, _ = curve_trial.outline(curves)
        domain = translate(original, *-np.array(original.bounds[:2]))
        count = args.count or round(domain.area / 157600)
        try:
            cells, unit = scaffold(domain, count, args.seed, profile, time.monotonic() + 120)
            areas = np.array([cell.area for cell in cells]) / unit ** 2
            target = asked_spread(profile, count, unit)
            row = {
                "region": path.name, "n": count, "seed": args.seed,
                "target_cv": round(float(target.std() / target.mean()), 4),
                "kept_cv": round(float(areas.std() / areas.mean()), 4),
            }
        except Exception as exc:
            row = {"region": path.name, "error": f"{type(exc).__name__}: {exc}"}
        if "kept_cv" in row:
            total += 1
            if row["kept_cv"] < 0.9 * row["target_cv"]:
                lost += 1
                row["LOST"] = True
        print(json.dumps(row, ensure_ascii=False), flush=True)
    print(f"# regions {total}, spread lost in {lost}")


if __name__ == "__main__":
    main()
