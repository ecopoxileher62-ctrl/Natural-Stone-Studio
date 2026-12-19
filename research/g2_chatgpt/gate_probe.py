"""Probe the failing gates of one region under several seeds, cheaply.

The joint search is given a short budget so the run reports the gate
that still fails instead of spending the whole budget on a layout that
cannot pass. The partition, the seam allocation and the joint search are
the frozen ones.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path


def probe(folder: Path, seed: int, budget: float = 90.0):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from stone_limit_worker import run

    out = folder / f"probe-{seed}"
    if out.exists():
        for item in sorted(out.iterdir()):
            item.unlink() if item.is_file() else None
    out.mkdir(parents=True, exist_ok=True)
    limits = folder / "limits.json"
    started = time.monotonic()
    try:
        ok = run(folder / "source.dxf", "A", seed, 300, (1800.0, 1200.0),
                 out, limits, desktop=True, reference_layout=True, budget=budget)
    except Exception as exc:
        return {"seed": seed, "error": type(exc).__name__, "detail": str(exc)[:200],
                "seconds": round(time.monotonic() - started, 1)}
    first = out / "joint-first.json"
    violations = []
    if first.is_file():
        data = json.loads(first.read_text(encoding="utf8"))
        violations = data["report"]["violations"]
    report = out / "report.json"
    local_pass = None
    if report.is_file():
        local_pass = json.loads(report.read_text(encoding="utf8")).get("local_pass")
    return {"seed": seed, "pass": bool(ok), "local_pass": local_pass,
            "violations": violations, "seconds": round(time.monotonic() - started, 1)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--budget", type=float, default=90.0)
    args = parser.parse_args()
    for seed in args.seeds:
        print(json.dumps(probe(args.folder, seed, args.budget), ensure_ascii=False),
              flush=True)


if __name__ == "__main__":
    main()
