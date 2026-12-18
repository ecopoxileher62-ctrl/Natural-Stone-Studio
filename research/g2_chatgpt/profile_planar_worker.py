"""Opt-in profiler for the real planar worker; does not alter generation logic.

Run inside the bundled/runtime Python from the repository root:
  python research/g2_chatgpt/profile_planar_worker.py <prepared-request-folder>
      --profile <output.prof> --report <profile-report.json>

The request folder must be a disposable, fully prepared worker request folder.
The normal planar_worker output is produced in that folder's actual/ directory.
cProfile adds overhead: use this run to locate hotspots, not as the official
unprofiled wall-time baseline. Keep the input CAD, request.json, seed, style,
stock dimensions, Python/dependency versions and machine fixed for comparisons.
"""
from __future__ import annotations

import argparse
import cProfile
import json
import platform
import runpy
import sys
import time
from pathlib import Path
import pstats


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request_dir", type=Path)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--top", type=int, default=60)
    args = parser.parse_args()

    request_dir = args.request_dir.resolve()
    if not (request_dir / "request.json").is_file():
        parser.error(f"request.json not found in {request_dir}")

    worker = Path(__file__).with_name("planar_worker.py").resolve()
    if not worker.is_file():
        parser.error(f"planar_worker.py not found: {worker}")

    profile_path = args.profile.resolve()
    profile_path.parent.mkdir(parents=True, exist_ok=True)
    report_path = (args.report or profile_path.with_suffix(".json")).resolve()
    report_path.parent.mkdir(parents=True, exist_ok=True)

    profiler = cProfile.Profile()
    previous_argv = sys.argv[:]
    started = time.perf_counter()
    try:
        sys.argv = [str(worker), str(request_dir)]
        profiler.enable()
        runpy.run_path(str(worker), run_name="__main__")
    finally:
        profiler.disable()
        sys.argv = previous_argv

    elapsed = time.perf_counter() - started
    profiler.dump_stats(str(profile_path))
    stats = pstats.Stats(profiler)
    rows = []
    for (filename, line, function), (primitive, calls, self_s, cumulative_s, _callers) in stats.stats.items():
        rows.append({
            "file": filename,
            "line": line,
            "function": function,
            "primitive_calls": primitive,
            "calls": calls,
            "self_seconds": round(self_s, 6),
            "cumulative_seconds": round(cumulative_s, 6),
        })
    rows.sort(key=lambda row: (row["cumulative_seconds"], row["self_seconds"]), reverse=True)

    payload = {
        "schema": "nss-planar-worker-profile-v1",
        "profiling_overhead_note": (
            "cProfile is enabled for this run. elapsed_seconds is diagnostic only "
            "and must not be used as the unprofiled performance baseline."
        ),
        "worker": str(worker),
        "request_dir": str(request_dir),
        "profile_file": str(profile_path),
        "elapsed_seconds_profiled": round(elapsed, 6),
        "python": sys.version,
        "platform": platform.platform(),
        "total_calls": stats.total_calls,
        "primitive_calls": stats.prim_calls,
        "profile_total_seconds": round(stats.total_tt, 6),
        "top_cumulative": rows[:max(1, args.top)],
    }
    report_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "profile": str(profile_path),
        "report": str(report_path),
        "elapsed_seconds_profiled": payload["elapsed_seconds_profiled"],
        "total_calls": payload["total_calls"],
        "top_cumulative": rows[:min(15, max(1, args.top))],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
