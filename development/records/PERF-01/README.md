# PERF-01 baseline profiling utility

This utility runs the **existing** planar worker once under Python's deterministic profiler. It does not patch or modify the generation engine, geometry, thresholds, style profiles, or output logic.

## Windows trial/runtime command

Run from the repository root using the same Python executable and dependency environment as the trial application:

```powershell
python research/g2_chatgpt/profile_planar_worker.py <prepared-request-folder> --profile <output-folder>\planar.prof --report <output-folder>\planar-profile.json
```

The request folder must be a disposable, fully prepared worker request folder containing `request.json` and `source.dxf`. The worker writes its normal result to `actual\` under that folder. Do not profile over a user's only project or overwrite a prior run.

The JSON report lists cumulative and self time by function, call counts, Python version and platform. Open the `.prof` file with a compatible pstats viewer for deeper inspection.

**Important:** cProfile adds overhead. Its elapsed time is diagnostic only, not the official baseline. Record a separate unprofiled run with the same input and settings. Keep the CAD SHA-256, style, seed, stock dimensions, Python/dependency versions and machine fixed. Never infer a speedup from different inputs.

## Scope

The first pass is hotspot attribution only. No generation candidate, iteration, geometry precision, quality gate, topology, or style behavior is changed. The next implementation must be justified by this profile and pass same-input geometry equivalence checks.
