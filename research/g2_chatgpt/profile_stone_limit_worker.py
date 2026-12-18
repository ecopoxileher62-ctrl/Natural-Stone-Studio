"""Profile the exact existing stone_limit_worker CLI without changing its logic.

Example (Windows, same packaged Python/runtime):
  python research/g2_chatgpt/profile_stone_limit_worker.py input.dxf B 44 26 out --net 1180 580 --profile perf/worker.prof --report perf/worker.json

Pass the same arguments used by the application worker. Use a disposable output
folder. cProfile adds overhead; use only to attribute hotspots, never as the
official wall-clock benchmark.
"""
from __future__ import annotations
import argparse
import cProfile
import json
import platform
import pstats
import runpy
import sys
import time
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--top", type=int, default=80)
    args, worker_args = parser.parse_known_args()
    if len(worker_args) < 5:
        parser.error("expected worker arguments: src style seed count out --net LONG SHORT [--limits FILE]")
    worker = Path(__file__).with_name("stone_limit_worker.py").resolve()
    if not worker.is_file():
        parser.error(f"worker not found: {worker}")
    profile_path = args.profile.resolve()
    profile_path.parent.mkdir(parents=True, exist_ok=True)
    report_path = (args.report or profile_path.with_suffix(".json")).resolve()
    report_path.parent.mkdir(parents=True, exist_ok=True)
    profiler = cProfile.Profile()
    exit_code = 0
    previous_argv = sys.argv[:]
    started = time.perf_counter()
    try:
        sys.argv = [str(worker), *worker_args]
        profiler.enable()
        runpy.run_path(str(worker), run_name="__main__")
    except SystemExit as exc:
        exit_code = exc.code or 0
    finally:
        profiler.disable()
        sys.argv = previous_argv
    elapsed = time.perf_counter() - started
    profiler.dump_stats(str(profile_path))
    stats = pstats.Stats(profiler)
    rows = []
    for (filename, line, function), (primitive, calls, self_s, cumulative_s, _callers) in stats.stats.items():
        rows.append({
            "file": filename, "line": line, "function": function,
            "primitive_calls": primitive, "calls": calls,
            "self_seconds": round(self_s, 6),
            "cumulative_seconds": round(cumulative_s, 6),
        })
    rows.sort(key=lambda row: (row["cumulative_seconds"], row["self_seconds"]), reverse=True)
    payload = {
        "worker_exit": exit_code,
        "schema": "nss-stone-limit-worker-profile-v1",
        "warning": "cProfile overhead is included; elapsed_seconds_profiled is diagnostic, not the official baseline.",
        "worker": str(worker), "worker_args": worker_args,
        "profile_file": str(profile_path),
        "elapsed_seconds_profiled": round(elapsed, 6),
        "python": sys.version, "platform": platform.platform(),
        "total_calls": stats.total_calls, "primitive_calls": stats.prim_calls,
        "profile_total_seconds": round(stats.total_tt, 6),
        "top_cumulative": rows[:max(1, args.top)],
    }
    report_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "profile": str(profile_path), "report": str(report_path),
        "elapsed_seconds_profiled": payload["elapsed_seconds_profiled"],
        "total_calls": payload["total_calls"],
        "top_cumulative": rows[:min(20, max(1, args.top))],
    }, ensure_ascii=False, indent=2))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
