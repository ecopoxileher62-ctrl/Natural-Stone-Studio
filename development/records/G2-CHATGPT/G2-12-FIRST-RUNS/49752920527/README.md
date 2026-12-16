# G2-12 second multi-fixture CI run — 49752920527

Run [#49752920527](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49752920527) tested commit `7c8a3628cba84001a6b84d53170b31ae64bc789c`.

The 1e-7 mm conservative parent mapping-bound correction resolved the previous SPLINE sampled-chord-error comparison. The G2 test suite still ran 119 tests with six failed subtests, all from SPLINE. ARC, bulge and hole passed G0→G1. SPLINE G0 passed exactly once with 37 faces, local_pass=true, four-way/near-four-way=0, area error=0, overlap=9.31e-10 mm², CAD delta=0 and wall drift=0. The G1 conversion then correctly rejected boundary node 23 because its movement to the source-only request ring was 0.0113152654 mm, exceeding the unchanged 0.01 mm bound by 0.0013152654 mm.

This is a real geometric approximation issue, not numerical noise and not permission to increase the tolerance. The source-only request polyline must be more finely sampled so any G0 boundary node lies within the 0.01 mm reconciliation bound. The follow-up implementation adaptively refines original native CAD source intervals to a 0.005 mm target (half the limit), with points evaluated directly on the original native spans. The original CAD outline and frozen G0 generator remain unchanged.

The runtime now correctly reports `generator_invoked=true` and count 1 for the post-G0 reconciliation failure. The exact failure, four artifact IDs and ZIP SHA-256 values are retained in `failure-summary.json` and `artifact-manifest.json`.

All artifacts are retained for 90 days. G2-12 remains NOT VERIFIED until the next full-head CI run passes all four G0→G1 conversions and the governance/recovery/attribution gates.
