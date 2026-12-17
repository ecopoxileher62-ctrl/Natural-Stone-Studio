# G2-11 — Fixed G0 diagnostic generation and G1 result conversion

Date: 2026-12-16  
Owner: ChatGPT / Chat  
Issue: #61  
PR: #70  
Branch: `chatgpt/g2-core-20261216-r2`  
Base implementation commit: `bfad61b688a6f5bdd53c806fcfc6cdd643e55fce`

Status: **PASS — fixed ARC diagnostic G0→G1 integration only. Overall G2 and production QA remain NOT VERIFIED.**

## Fixed execution scope

- Original native CAD source: ARC, SHA-256 `c70e1f0f650975ea86ce1889e54f1e3fc47b80bfed29128f61f711940ffa8837`.
- Style: A, bound by the registered original source-image SHA and frozen G0 style profile.
- Seed: 43.
- Piece count: 38, derived by the G2-10 content-addressed preflight planner.
- Stock net: 1170×570 mm, explicitly the historical diagnostic fixture only; not a vendor specification.
- Invocation: direct `curve_trial.py --worker`, one process invocation, 90-second limit, no retry/seed scan.
- Release: diagnostic-only; production QA remains NOT VERIFIED.

## Implementation

1. `native_boundary_runtime.py` now exposes `generate` only as a diagnostic operation, with the fixed scope reported by capabilities.
2. `g0_generation_runtime.py` validates the JCS request envelope, resolves exact original CAD bytes by SHA, independently reopens/revalidates the source mapping, runs the fixed G0 generator once, and preserves source/output logs.
3. Every generated native boundary chord is re-evaluated against the original CAD curve using 257 samples. Source entities, spans, parameter direction and complete interval coverage are checked.
4. G0 face grade and the G0 `circular_edges` counter are recomputed through the same archived G0 helpers; GradeClassifier `effective_edges` is not substituted.
5. `g0_bridge.build_g1_result` now supports one G1 boundary segment per native chord mapping, adds canonical boundary chord nodes, preserves face-cycle direction, and accepts the actual request-envelope digest, seed attempt and engine identity.
6. G1 generation-result JSON Schema, semantic topology checks, result-envelope correlation and asynchronous job lifecycle are exercised through a separate worker process.
7. CI uploads the exact input DXF, G0 geometry/report/DXF, G1 request/result/envelope, job messages, source-code manifest and SHA-256 output index as a run artifact.

## Acceptance criteria for this diagnostic package

- Exactly one generator invocation; requested/effective seed both 43; no recovery attempt.
- G0 report local_pass true; zero four-way and near-four-way junctions; overlap/area checks pass.
- Original CAD SHA matches; every source span is fully mapped; native vertices/endpoints and 257-sample chord errors meet the archived candidate bound.
- G1 result schema valid; unique shared seams have exactly two opposite face uses; boundary segments have one owner; faces close; areas and grade summary conserve.
- Every G1 result boundary segment references a source mapping from the request and echoes its span/parameter/direction/chord evidence.
- Result envelope echoes request ID, job ID and RFC 8785 request digest.
- Design/fabrication/delivery QA remain NOT VERIFIED; no vendor stock or production release is inferred.

## Known production blockers retained

- Nine tolerance fields remain candidate, not approved.
- The 120 m² archived G0 geometry still lacks its original CAD input provenance.
- No verified supplier stock specification, positive height, process allowances or supplier evidence is available.
- The fixed ARC run is a diagnostic integration proof, not arbitrary customer CAD coverage, ABCDE regeneration, visual acceptance or production release.
- 3D cutting and batch nesting remain G5 scope.

## CI and evidence

Pending the first full-head CI run on this implementation. The workflow is configured to upload `G2-11-ARC-seed43-<commit>` for artifact retrieval and repository archival. Update this report only after the actual run, logs and artifact hashes are verified.

## First full-head CI attempt and correction

GitHub Actions Run #49741107274 failed during G1 operation dispatch before the G0 generator was invoked. The runtime's generic operation-schema selector looked for `generateRequest` in `operation-payloads.schema.json`; G1 v1.0 instead defines generation payloads in the dedicated `generation-request.schema.json` and `generation-result.schema.json` files. The frozen G1 schemas were not changed. The failed request returned `generator_invoked=false`; no G0 geometry was generated in that run.

Correction: `native_boundary_runtime.py` now routes `generate` requests directly to the dedicated frozen generation-request schema and validates the completed payload against the dedicated generation-result schema. Other operations continue using the operation-payload selector. The new integration test name for the capabilities response was also corrected to describe its fixed diagnostic generation capability.

The CI run executed 102 G2 tests and reported one error in the new G2-11 test class setup; the remaining suite tests completed. The failure artifact was uploaded (Artifact ID `16972955300`, 997 bytes, ZIP SHA-256 `787a537f48972883bfd5976e1e6db94fc6421dd01826fde9479f92660d89241c`). It contains the pre-invocation failure evidence only. The corrected full-head CI run is pending; G2-11 remains NOT VERIFIED.


## CI history and failure evidence

### Run #49741107274 — schema routing failed before G0 invocation

The first attempt failed because the generic operation-schema selector looked for a nonexistent `generateRequest` entry in `operation-payloads.schema.json`. G1 v1.0 defines generation request/result payloads in the dedicated frozen `generation-request.schema.json` and `generation-result.schema.json`. The worker failed closed with `generator_invoked=false`; no G0 geometry was generated. The dedicated-schema routing correction was committed without changing the G1 schemas.

### Run #49741563100 — G0 executed once; archived segmentation mismatch

The second attempt invoked G0 once on the fixed ARC/A/43/38 case and passed the G0 local gate. Fresh output contained 38 faces, 119 total edges, 29 boundary edges / 142 boundary chords, zero four-way and near-four-way junctions, zero area error and no local violations. G1 rejected the conversion because the request had been built from archived G0 segmentation (144 mappings). This showed the request boundary must not be derived from a previous G0 output.

### Run #49741752559 — same old mapping path, captured evidence

This run used commit `f1d5952d8af364a60a04f3c14863ca02eea762f0`, which predates the source-only request-boundary implementation described below. It repeated the old `G1_REQUEST_RESULT_BOUNDARY_MISMATCH` (fresh 142 mappings versus archived request 144). It is not a test of the current source-only reconciliation patch.

GitHub Actions artifact:
- Run: [#49741752559](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49741752559)
- Artifact ID: `16972922122`
- Artifact size: 154,673 bytes
- ZIP SHA-256: `9c394e096dffca65825c9f85fc17e7528cf04b560d7e644537440d6529a9caf4`
- The artifact includes the original CAD input, G0 geometry/report/DXF, worker failure, job transcript and generated preview. The preview is not used as an acceptance reference.

## Source-only request boundary and exact G1 ring reconciliation

The request boundary is rebuilt from the original ARC CAD entities and source spans, not from archived G0 output. It uses the same native FINE sampling and worker-derived project origin as the frozen G0 source reader. The transform object contains only the fields allowed by the frozen G1 schema.

Fresh G0 edges are mapped onto those immutable source intervals. Each G1 result boundary segment is a portion of the request-ring chord; it carries the corresponding native source interval and independently measured 257-sample curve deviation. Mapping coverage must be exact, gap-free and overlap-free.

The adapter then creates a separate G1 geometry copy:
1. Map each generated boundary contact node to the request chord at its native source parameter.
2. Require all adjacent source spans to agree at shared corner nodes.
3. Move every incident shared-seam endpoint by canonical node ID, preserving one shared seam object.
4. Rebuild each boundary edge from its ordered request-ring chord pieces.
5. Reject any node movement above the request chord-error tolerance.
6. Keep original `g0-geometry.json`, `g0-report.json` and `g0-network.dxf` unchanged; save `g1-reconciled-geometry.json` separately.

The G1 result is then validated with the frozen generation-result schema, full G1 semantic checks, source-mapping interval checks, polygon coverage/overlap/area checks, and request/result envelope digest binding. The test also asserts that each result segment endpoint lies on its exact request chord.

This approach addresses the geometric reason a strict (10^{-5},mathrm{mm}^2) area gate cannot accept two different polygonal approximations of the same native curve. It does not relax that gate or modify G0. The source-only reconstruction and reconciliation implementation has not yet passed full-head CI; no G2-11 PASS is claimed.


## Run #49745858603 — first full source-only boundary reconciliation

GitHub Actions run [#49745858603](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49745858603) executed commit `ca282821736e3427704006063d12dd5b50b304b2`.

### What passed in the real run

- Original ARC CAD SHA matched; style A, seed 43, 38 pieces and the fixed 1170×570 mm diagnostic net were preserved.
- G0 was invoked exactly once and returned code 0; G0 local quality gate passed.
- G1 request boundary was rebuilt from original CAD only: 123 source mappings across four native source spans.
- Fresh G0 boundary mapped to 144 result segments; all 123 request mappings were covered exactly once.
- G1 generation-result JSON Schema validation passed and a result payload/envelope was constructed.
- Internal G1 topology validation passed: 38 faces, 90 shared seams, all seams unique/two-sided, all boundary segments single-owner.
- Boundary reconciliation covered all 29 G0 boundary edges and nodes; 21 shared-seam endpoints were updated through canonical node IDs. Maximum node movement was 0.009892469947861846 mm against the 0.01 mm candidate chord-error bound.
- Original G0 geometry/report/DXF and the separate `g1-reconciled-geometry.json` were all retained.

### Remaining CI failure — floating-point zero on straight source spans

The full suite ran 112 tests; two assertions failed at the same strict source-mapping chord-error comparison. Three LINE result segments returned tiny positive distances (1.15984316530463e-12, 1.6366404353466431e-12 and 2.0463630789890885e-12 mm) against a mathematically exact 0.0 mm LINE mapping bound. No ARC mapping exceeded its bound.

The downloaded artifact was independently reconstructed with Shapely:
- all 38 face polygons valid;
- sum of face areas and union area: 5,985,493.793577252 mm²;
- request-region area: 5,985,493.793577251 mm²;
- overlap: 0 mm²; uncovered: 0 mm²; outside: 0 mm²;
- zero face area readback mismatches.

This independent geometry check is supporting evidence only; the CI run remains failed because the strict source-mapping validator did not pass.

### Correction committed for the next run

The runtime now defines `NUMERICAL_CHORD_ZERO_FLOOR_MM = 1e-10` and normalizes only computed errors at or below this floor to exact zero. The floor is 1,000 times smaller than the 1e-7 mm candidate endpoint-join value and is used solely to remove floating-point distance noise on collinear points. It does not change the geometry, chord-error candidate (0.01 mm), area tolerance (1e-5 mm²), endpoint policy, G1 schema or any production gate. The regression test requires LINE result mappings to report exactly 0.0 mm.

### Evidence artifact

- Artifact ID: `16975225155`
- ZIP SHA-256: `6f44e2a6306bed673d421d967a77b8094e79295708631785af884764e8ec3135`
- Size: 387,064 bytes
- Link: [Run #49745858603 artifact](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49745858603/artifacts/16975225155)
- Exact file hashes and independent geometry findings: `development/records/G2-CHATGPT/G2-11-FAILED-RUNS/49745858603/artifact-manifest.json`

The numerical-floor correction is committed separately. G2-11 remains NOT VERIFIED until the next full-head CI run passes all G2, governance, recovery and attribution checks. Production design/fabrication/delivery QA remain NOT VERIFIED.


## Final acceptance — CI Run #49746629226

Run [#49746629226](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49746629226), commit `b01f3ce479a7c36824ff6cc10e12388df52ee45d`, completed SUCCESS.

- G2 regression suite: **112/112 PASS**.
- G1 generation-result JSON Schema: PASS.
- Full G1 semantic/source-mapping and RFC 8785 request/result binding: PASS.
- G0 fixed ARC generator: exactly one invocation, return code 0, local quality gate PASS.
- 38 faces, 90 unique two-sided shared seams, 29 boundary edges, 144 G1 result boundary segments mapped from 123 immutable request chords.
- Boundary reconciliation: 29 nodes/edges; 21 shared-seam endpoints updated through canonical node IDs; maximum node movement 0.009892469947861846 mm ≤ 0.01 mm.
- Governance integrity PASS; recovery integrity PASS; governance tests 30/30 PASS; attribution 44 update logs / 101 changed paths PASS.

The prior CI failure on three straight-line mappings was resolved by normalizing only computed distances ≤1e-10 mm to exact zero. No geometric tolerance, G1 schema, G0 source or candidate policy was changed.

Evidence artifact: ID `16974357412`, 386,827 bytes, ZIP SHA-256 `5b85c472ceeb6fa181283eaae47a1e6f4270439b9593071bc418479efeebcc78`. The exact run output and per-file hashes are archived under `development/records/G2-CHATGPT/G2-11-PASS-RUNS/49746629226/`.

**G2-11 is DONE/PASS within its fixed ARC diagnostic scope.** It does not certify arbitrary CAD generation, visual acceptance, vendor stock, production fabrication or production release. Nine tolerance values remain candidate/not approved; original A-120m2-seed23 input CAD remains missing; real vendor stock/height evidence remains missing. Overall G2 remains NOT VERIFIED and G3 remains BLOCKED.
