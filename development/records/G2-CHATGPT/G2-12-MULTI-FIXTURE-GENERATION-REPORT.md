# G2-12 — four-fixture native CAD diagnostic generation

Date: 2026-12-16  
Owner: ChatGPT / Chat  
Issue: #61  
PR: #70  
Branch: `chatgpt/g2-core-20261216-r2`  
Status: **G2-12 DONE / PASS — final full workflow Run #49756121762 SUCCESS (119/119 tests, all four G0→G1 results, governance/recovery and attribution). Overall G2 remains NOT VERIFIED.**

## 1. Fixed scope

The runtime is extended from G2-11 ARC-only to the four immutable G0-LIVE-REGION source fixtures:

| Fixture | Source SHA-256 | Style | Seed | Frozen preflight count | Diagnostic net |
|---|---|---|---:|---:|---|
| ARC | `c70e1f0f650975ea86ce1889e54f1e3fc47b80bfed29128f61f711940ffa8837` | A | 43 | 38 | 1170×570 mm |
| SPLINE | `1bc2532ddcec3a89d3d4721c19a4269d0458fa294f20b0c2f6f70e6e63b1db87` | A | 43 | 37 | 1170×570 mm |
| bulge | `b32bcf447b31c89d9712c3dbb7f4492245cae195c39911d91db94163d3067b61` | A | 43 | 39 | 1170×570 mm |
| hole | `7ed6b68bac0a855be42d5628d6435e1bcd0cdc748848317227728a29d100cd48` | A | 43 | 39 | 1170×570 mm |

The G2-11 task identifier remains ARC-only. G2-12 uses a separate task identifier and admits only these four exact source hashes. Other source hashes, styles, seeds, counts, net dimensions and production requests fail closed.

## 2. Runtime changes

- Replaced the single ARC source/count constant with a content-addressed four-fixture allowlist and frozen per-fixture counts.
- Kept style A, seed 43, 1170×570 mm diagnostic net, 90-second one-shot timeout and zero retry/fallback behavior unchanged.
- G2-11 remains restricted to ARC; a regression test explicitly verifies that a SPLINE request is rejected before generator invocation when the task scope is G2-11.
- The archived comparison geometry is selected by the resolved fixture name. Exact archived replay is recorded as evidence but is not a pass condition: the deterministic G2-10 preflight count intentionally differs from the 38-piece archived output for SPLINE, bulge and hole.
- Run manifests identify both the task and fixture. Each case writes to an independent output directory.
- The G1 worker capabilities now accurately advertise the four fixed diagnostic source fixtures and their one-attempt limits.

No G0 source, generator, style image/profile, historical output, G1 schema or production tolerance value is modified.

## 3. Test coverage added

Seven multi-fixture test methods run after the existing G2-11 ARC regression. The setup attempts all four fixtures even if an earlier case fails; failures are preserved and later fixtures are still attempted. There is no automatic retry, alternate seed or changed piece count.

For every fixture the tests require:
1. exact original CAD SHA resolution and independent source-only boundary reconstruction;
2. one G0 invocation, exact style/seed/count/net binding and G0 local quality pass;
3. zero four-way/near-four-way junctions, overlap and area gates within the frozen diagnostic criteria;
4. G1 generation-result JSON Schema and full semantic/topology validation;
5. exact source mapping interval coverage, source direction and native chord-error checks;
6. canonical request-ring reconciliation, all incident shared-seam endpoint updates and bounded node displacement;
7. RFC 8785 request/result binding, one accepted/start/progress/terminal lifecycle with exactly one terminal;
8. separate original G0 geometry/report/DXF, reconciled G1 geometry and per-file SHA-256 evidence;
9. design/fabrication/delivery QA remaining NOT VERIFIED.

## 4. CI evidence design

The governance workflow uploads one independent artifact per fixture:
- G2-12 ARC seed 43
- G2-12 SPLINE seed 43
- G2-12 bulge seed 43
- G2-12 hole seed 43

Each artifact contains original source DXF, G0 geometry/report/network DXF, separately reconciled G1 geometry, G1 request/result/result envelope, generator stdout/stderr, job transcript, run manifest and per-file SHA-256 values. Upload steps run even when tests fail so failed/partial outputs remain available.

The full governance workflow must pass G2 regression, G1 schema validation, governance integrity, recovery integrity, governance unit tests and named attribution before G2-12 can be closed.

## 5. Acceptance boundaries

- This work only expands diagnostic G0→G1 generation coverage across four existing fixed CAD fixtures.
- It is not arbitrary customer CAD support, not a visual acceptance exercise and not production release.
- Nine production tolerance values remain candidate/not approved.
- Original CAD provenance for A-120m2-seed23 (16766×7153 mm generated output) remains NOT RECOVERED. The separate M9-07 12000×10000 mm rectangle is not a substitute.
- Real vendor stock/height documentation remains missing.
- Production design/fabrication/delivery QA remain NOT VERIFIED.
- G3 remains BLOCKED.

**Current disposition:** implementation committed for full-head CI. G2-12 remains IN PROGRESS until all four cases and the full governance gate pass. Any fixture failure blocks completion without adjusting the fixed matrix.


## 6. First full-head CI run — one source-mapping bound discrepancy

GitHub Actions [Run #49751575362](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49751575362) on commit `eb3044a7c9756c8c92daf9669074cb53c67c7841` completed FAILURE after the G2 suite ran 119 tests (6 failed subtests, all caused by the same SPLINE fixture status). G1 schema validation passed. Governance, recovery and attribution steps were skipped because the G2 test step failed. All four separate fixture artifacts were successfully uploaded.

### Real fixture results

| Fixture | G0 generator | G0 local gate | G1 result conversion | Evidence |
|---|---|---|---|---|
| ARC | 1 call, code 0, 38 faces | PASS | PASS | 90 seams, 29 boundary edges, 123 mappings → 144 result segments |
| SPLINE | 1 call, code 0, 37 faces | PASS | BLOCKED by one mapping chord-error comparison | 0 four-way, 0 area error, 9.31e-10 mm² overlap, 0 CAD delta |
| bulge | 1 call, code 0, 39 faces | PASS | PASS | 93 seams, 32 boundary edges, 218 mappings → 239 result segments |
| hole | 1 call, code 0, 39 faces | PASS | PASS | 87 seams, 53 boundary edges, 460 mappings → 490 result segments |

For all three completed G1 cases, shared seams are unique/two-sided, boundary segments single-owner, grade area is conserved, and request-ring reconciliation is within the 0.01 mm candidate bound. Maximum boundary-node displacement: ARC 0.009892469947861846 mm; bulge 0.00990224560859037 mm; hole 0.003708507472642938 mm. All four G0 local runs reported zero four-way and near-four-way junctions, zero area error and local_pass=true.

### SPLINE root cause

The SPLINE child result segment measured `0.00271027210404524 mm` chord error. Its parent request mapping's separate 257-point sample grid reported `0.0027102601509304152 mm`. Difference: `1.19531148248e-8 mm`. Both are well below the unchanged `0.01 mm` effective chord-error policy. The two 257-point grids have different parameter phase because one is sampled over the complete parent mapping and the other over a face-contact child interval. The strict validator correctly rejected a result measurement greater than the recorded mapping bound, but the recorded parent bound was only a sampled maximum, not a conservative upper bound.

The first-run failure terminal also incorrectly reported `generator_invoked=false`: the error was raised after G0 completed, but the post-generator mapping exception did not attach invocation details. The preserved artifact proves the actual G0 invocation: original input SHA matches, fresh 37-face geometry/report/network DXF exist, stdout confirms the native input was processed, return code was 0, and local_pass=true. This is a failure-attribution defect, not a G0 failure.

### Correction committed for rerun

The source-only request builder now stores a conservative parent mapping chord-error bound: sampled maximum plus at most `1e-7 mm`, capped at the unchanged request chord-error limit. It separately records the actual sampled maximum and the margin used. The actual child-segment error is still independently measured and checked against the original `0.01 mm` limit without any added margin. This is a numerical upper-bound allowance for sample-grid phase, not a tolerance-policy increase.

Post-G0 mapping failures now retain `generator_invoked=true`, invocation count 1, fixture, source SHA, seed, count and output directory. Regression assertions verify the margin is capped at 1e-7 mm and the mapping upper bound does not exceed the unchanged 0.01 mm policy. The four fixed counts and seed remain unchanged.

### First-run artifact index

See `G2-12-FIRST-RUNS/49751575362/README.md`, `artifact-manifest.json` and `failure-summary.json`. Each fixture artifact is retained for 90 days. G2-12 remains IN PROGRESS until a new full-head CI run proves all four G1 conversions and the full governance/recovery/attribution gate.


## 7. Second full-head CI run — SPLINE boundary node exceeded the unchanged 0.01 mm reconciliation bound

GitHub Actions [Run #49752920527](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49752920527) on commit `7c8a3628cba84001a6b84d53170b31ae64bc789c` ran 119 tests; six failed subtests all came from the same SPLINE case. The previous parent/child sampled chord-error comparison now passed. ARC, bulge and hole again completed G0→G1 successfully. All four G0 generator invocations returned code 0 and passed their local gates. G1 schema validation passed; governance/recovery/attribution were skipped after the G2 test failure.

SPLINE G0 again passed with 37 faces, four-way/near-four-way 0, area error 0, overlap 9.313225746154785e-10 mm², CAD delta 0 and wall drift 0. The G1 conversion advanced through source mapping and failed at boundary reconciliation: canonical boundary node 23 would move `0.0113152654 mm`, exceeding the unchanged `0.01 mm` request chord tolerance by `0.0013152654 mm`. The worker now correctly records `generator_invoked=true`, invocation count 1 and the output directory.

This proves that adding a conservative 1e-7 mm parent mapping sample-grid bound fixed the prior comparison but did not make the source-only request polyline sufficiently fine for every arbitrary G0 boundary node. The correct repair is not to raise the 0.01 mm limit: refine the source-only request ring at the original native CAD curve until each mapping chord has a maximum measured error no greater than half the policy limit (0.005 mm). Each new ring point is evaluated directly on the original native source span. The request boundary becomes a more accurate polyline approximation of the same immutable CAD boundary; the original CAD, G0 generator, project transform and tolerance policy remain unchanged.

The next commit uses the frozen native Span.samples adaptive algorithm at a 0.005 mm target: circular arcs use the native analytic curvature subdivision and splines use the native control-polygon Bezier bound. Its existing subdivision/segment caps fail closed if the target cannot be reached. It records refinement split count, maximum depth, target error, actual maximum error and the existing capped parent-bound margin. Tests require actual source mapping error ≤0.005 mm, bound ≤0.01 mm and at least one refinement split for SPLINE. The final G1 node displacement gate remains 0.01 mm.

Second-run artifacts and hashes are archived in `G2-12-FIRST-RUNS/49752920527/`. G2-12 remains IN PROGRESS; the next full-head CI must pass all four fixtures and all governance/recovery/attribution gates.


## 8. Sampling refinement implementation optimized to the frozen native sampler

The first implementation of G2-12 source-ring refinement used a second Python recursion that sampled 257 points on every candidate interval at every recursion level. This was correct in intent but added unnecessary cost because the archived G0 native sampler already has stronger, curve-specific guarantees:
- circular arcs: analytic curvature-based subdivision from the radius and parameter span;
- splines/Bezier spans: control-polygon flatness bound with de Casteljau subdivision;
- lines: exact endpoints, zero chord error;
- built-in fail-closed limits: arc segment cap and spline subdivision depth/segment cap.

The current implementation therefore calls the frozen `Span.samples(start, end, 0.005)` directly, while retaining the original `native.FINE=0.01` sample count as the comparison baseline. It records the number of additional vertices, refinement algorithm, target and independently measured 257-sample maximum. This is more efficient and uses the same native curve model as G0; it does not edit `native.py`, G0 generator source or the original CAD. The actual 0.01 mm boundary-node movement gate remains unchanged.

The full-head CI run on the custom-recursion commit is superseded by this optimized native-sampler implementation. G2-12 remains NOT VERIFIED until the new commit passes all four cases and the full governance/recovery/attribution gate.


## 9. Optimized native-sampler full-head CI — four-fixture functional PASS

GitHub Actions [Run #49755082597](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49755082597), commit `00e8a2f788a1f9e3cd4b1a374514a9600647d08b`, validates the optimized implementation that uses the frozen G0 native `Span.samples` routine at the 0.005 mm source-mapping target.

### Functional result

- G2 regression: **119/119 PASS**.
- G1 schema/semantic/source mapping/JCS: PASS.
- G0 generator: exactly one invocation per fixture; all four returned code 0 and passed local gates.
- Governance integrity: PASS.
- Recovery integrity: PASS.
- Governance unit tests: **30/30 PASS**.
- The only failing workflow step is the attribution audit, which identified five historical evidence files missing from previous update logs. No code, G0 geometry, G1 conversion, governance integrity or recovery test failed.

| Fixture | Faces | Shared seams | Boundary edges | Request mappings | Result segments | Max measured source chord error | Max boundary-node movement |
|---|---:|---:|---:|---:|---:|---:|---:|
| ARC | 38 | 90 | 29 | 173 | 194 | 0.00494557 mm | 0.00492776 mm |
| SPLINE | 37 | 87 | 37 | 393 | 414 | 0.00373551 mm | 0.00233079 mm |
| bulge | 39 | 93 | 32 | 308 | 329 | 0.00494557 mm | 0.00462637 mm |
| hole | 39 | 87 | 53 | 650 | 680 | 0.00473003 mm | 0.00299805 mm |

All four values remain below the unchanged 0.01 mm candidate limit; actual source-only request chords also meet the stricter 0.005 mm target. Every result has unique two-sided shared seams, single-owner boundary segments, grade-area conservation, complete source-span mapping, exact request/result digest binding and request-ring reconciliation. All design/fabrication/delivery QA remain NOT VERIFIED and production_ready/production_released remain false.

### Artifact index

The four artifacts are indexed in `G2-12-PASS-RUNS/49755082597/artifact-manifest.json`, including ZIP SHA-256 and run-manifest SHA-256:
- ARC artifact 16976834822
- SPLINE artifact 16978645719
- bulge artifact 16976884717
- hole artifact 16976719879

### Remaining governance-only correction

The final attribution audit listed five historical files not present in the union of signed update-log `files` arrays:
1. `development/records/G2-CHATGPT/G2-11-PASS-RUNS/49746629226/README.md`
2. `development/records/G2-CHATGPT/G2-11-PASS-RUNS/49746629226/artifact-manifest.json`
3. `development/records/G2-CHATGPT/G2-12-120M2-SOURCE-PROVENANCE-AUDIT.json`
4. `development/records/G2-CHATGPT/G2-12-120M2-SOURCE-PROVENANCE-AUDIT.md`
5. `development/records/G2-CHATGPT/G2-12-MULTI-FIXTURE-GENERATION-PLAN.md`

A new named attribution-correction log is being added for these five paths. Historical update logs remain unchanged. After the correction, rerun the full workflow; if attribution passes, the G2-12 diagnostic work package can be closed. Overall G2 remains NOT VERIFIED due separate production evidence/tolerance/provenance gates; G3 remains BLOCKED.


## 7. Final full-workflow attribution correction run

GitHub Actions [Run #49756121762](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49756121762), commit `e6690c8f564fd48961105bf8815ac60fbdbf4487`, completed SUCCESS:
- G2 regression 119/119 PASS (89.111s).
- All four fixed fixtures invoked G0 once and passed G1 schema, semantic topology, source mapping, request/result JCS binding and request-ring reconciliation.
- G1 schema validation PASS; governance integrity PASS; recovery integrity PASS.
- Governance unit tests 30/30 PASS (1.154s).
- Named attribution PASS: 49 update logs cover 120 changed paths.

The previous five-path attribution gap is closed by a new named correction log. No historical update log was rewritten. Exact artifact IDs and ZIP SHA-256 values for all four G2-12 fixture outputs and the G2-11 ARC output are in `G2-12-PASS-RUNS/49756121762/artifact-manifest.json`; per-artifact retention is 90 days.

**G2-12 is DONE/PASS for the fixed diagnostic matrix only.** This does not approve production tolerance policy, recover the A-120m2-seed23 source CAD, certify a real supplier stock specification/height, or establish production design/fabrication/delivery QA. Overall G2 remains NOT VERIFIED; G3 remains BLOCKED.
