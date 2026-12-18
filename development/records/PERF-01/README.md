# PERF-01 — Existing worker hotspot profiling

This is a diagnostic wrapper around the current stone_limit_worker.py CLI. It runs the same worker and passes through the same input arguments; it does not alter the generation algorithm, parameters, candidate counts, geometry precision, or quality gates.

## Windows usage

Use the exact Python executable from the trial package and the same arguments as the application's generator invocation. Use a new disposable output directory so existing evidence is not overwritten.

    python research/g2_chatgpt/profile_stone_limit_worker.py input.dxf B 44 26 perf-run --net 1180 580 --profile perf-run/worker.prof --report perf-run/worker-profile.json

If the normal worker command includes --limits limits.json, pass that argument unchanged too. If it does not, do not invent one.

The wrapper writes a standard .prof file for pstats viewers, JSON with function self/cumulative times and call counts, and the worker's ordinary generation outputs in the selected disposable output folder.

Important: cProfile adds overhead. This run is only for hotspot attribution. Record a separate unprofiled run using the exact same CAD, style, seed, count, stock net, request, Python/dependency versions and machine as the official wall-clock baseline.

## Evidence-led optimization gate

The candidate-score memoization experiment in this PR is only active in the size-limited path (a non-empty --limits file). The archived G3-83 sample's worker command did not include --limits, so that sample cannot demonstrate a benefit from this cache. Do not enable it globally without a representative A/B run showing cache hits and a real wall-time reduction.

The archived G3-83 run manifest records 7.075 seconds for one 6 m² / 26-face region. It is a small diagnostic sample, not the 120 m² benchmark and not evidence of a 10-second target. Profile the actual 120 m² input before choosing the next optimization.
