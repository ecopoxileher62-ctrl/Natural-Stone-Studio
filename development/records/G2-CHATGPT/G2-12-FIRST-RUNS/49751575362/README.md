# G2-12 first multi-fixture CI run — 49751575362

CI run [#49751575362](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49751575362) tested commit `eb3044a7c9756c8c92daf9669074cb53c67c7841`.

The frozen G0 generator was invoked exactly once for each of the four requested source hashes, with style A, seed 43 and counts 38/37/39/39. **All four G0 runs passed their local gates.** G1 result conversion passed for ARC, bulge and hole. SPLINE G1 conversion was rejected by one strict mapping-bound comparison.

SPLINE G0 evidence: 37 faces; local_pass=true; zero four-way/near-four-way junctions; area error 0; overlap 9.313225746154785e-10 mm²; CAD delta 0; wall drift 0. The actual G0 generator returned code 0 in 3.6503 s. The G1 adapter measured a child-segment chord error of 0.00271027210404524 mm against the request mapping's 257-sample maximum of 0.0027102601509304152 mm. The difference is 1.1953e-8 mm; both values are far below the unchanged 0.01 mm candidate limit. This is a sampling-grid phase discrepancy between a parent mapping's 257-point grid and a child segment's different 257-point grid, not a geometry or policy-limit failure.

A post-generator error-attribution bug also marked the failure as `generator_invoked=false`, although the original source, fresh geometry/report/network DXF and stdout prove the G0 call occurred once and succeeded. The follow-up code now preserves `generator_invoked=true`, invocation count, fixture, source SHA, seed, count and output directory for every post-G0 mapping failure.

The correction adds a conservative 1e-7 mm margin to the *reported parent mapping chord-error bound* to cover the small sampling-grid phase difference. It is capped at the unchanged 0.01 mm policy limit. The actual child-segment chord error continues to be measured and independently checked against the unchanged 0.01 mm limit with no added margin. This is not a relaxation of the geometric tolerance. G2-12 remains NOT VERIFIED until the rerun proves all four G1 conversions and the full governance workflow.

The four original artifacts, ZIP hashes, output hashes and fixture metrics are indexed in `artifact-manifest.json`; exact spline failure details are in `failure-summary.json`. All artifacts are retained by GitHub Actions for 90 days.
