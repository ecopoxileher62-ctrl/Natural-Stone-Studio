# G2-07 Native CAD → G1 Boundary Runtime Report

Date: 2026-12-16  
Owner: ChatGPT / Chat  
Issue: #61  
PR: [#70](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/pull/70)  
Branch: `chatgpt/g2-core-20261216-r2`  
CI: [Run #49725257405](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49725257405)  
Commit: `9310e7dc5f6e31875ab8e0a38c5a048ae857f23d`

Status: **G2-07 initial boundary-worker run PASS; worker-side native source re-evaluation hardening IN PROGRESS pending CI. Overall G2 remains NOT VERIFIED; G3 remains BLOCKED.**

## 1. Purpose

G2-06 had already passed the integrated G0/G1 regression and asynchronous message lifecycle tests. The next missing proof was a real local G1 operation running against original native CAD source mappings, rather than only schema fixtures or a synthetic boundary.

G2-07 implements and executes the frozen G1 `capabilities` and `validate_boundary` operations through a separate local Python NDJSON worker process. It does not implement or simulate paving generation.

## 2. Implementation

Files:
- `research/g2_chatgpt/native_boundary_runtime.py`
- `research/g2_chatgpt/test_native_boundary_runtime.py`
- `research/g2_chatgpt/g0_bridge.py`
- `research/g2_chatgpt/native_curve_audit.py`

The worker:
1. Validates the G1 request envelope and RFC 8785 request digest.
2. Emits schema-valid `accepted` and `job.started` messages.
3. Validates normalized outer/hole rings, closure, self-intersection, duplicate boundary segments, source entity/span references, exact parameter interval coverage and direction.
4. Emits a G1 schema-valid completed result or an explicit failed terminal.
5. Returns `needs_review` while tolerance policy status is candidate.
6. Advertises only `capabilities` and `validate_boundary`. A `generate` request returns `OPERATION_NOT_SUPPORTED`; no mock or G0 generator fallback is used.

### Root cause found and corrected

The original G2 adapter created one source mapping per G0 edge. Some G0 native curve edges contain many sampled vertices, while G1 indexes every adjacent normalized ring point pair. Therefore, one mapping per whole G0 edge left G1 ring segments unmapped.

The fix:
- Re-evaluates the exact original CAD source span using the archived native curve implementation.
- Retrieves the exact parameter sequence that produced the stored G0 edge points.
- Measures each adjacent chord's source-curve deviation using 257 samples.
- Creates exactly one G1 `source_segment_mapping` per normalized ring segment.
- Reverses parameter direction when the ring traverses an edge in reverse.
- Rejects missing/gapped/overlapping parameter coverage. It does not interpolate parameter values or synthesize provenance.

## 3. Original CAD fixtures and results

All four inputs are original fixed CAD sources from G0-LIVE-REGION. Their source SHA-256 matched the corresponding archived G0 geometry `input_sha256`; source parameter intervals were fully re-read and covered. Each archived G0 case remains `diagnostic_only=true` and `production_released=false`.

| Case | Original source SHA-256 | Source entities / spans | G0 boundary edges | G1 normalized ring segments / mappings |
|---|---|---:|---:|---:|
| ARC | `c70e1f0f650975ea86ce1889e54f1e3fc47b80bfed29128f61f711940ffa8837` | 4 / 4 | 30 | 144 |
| SPLINE | `1bc2532ddcec3a89d3d4721c19a4269d0458fa294f20b0c2f6f70e6e63b1db87` | 4 / 4 | 38 | 311 |
| Bulge | `b32bcf447b31c89d9712c3dbb7f4492245cae195c39911d91db94163d3067b61` | 1 / 4 | 32 | 237 |
| Hole | `7ed6b68bac0a855be42d5628d6435e1bcd0cdc748848317227728a29d100cd48` | 2 / 5 | 50 | 482 |

Each case:
- 38 archived G0 faces.
- Zero four-way nodes.
- Native source SHA matched.
- Native source parameter coverage PASS.
- G1 source mapping count equals the total normalized ring segment count exactly.
- Every measured per-chord error is within the archived 0.01 mm candidate chord limit.
- Boundary region result: geometrically valid, closed, no self-intersection, no duplicate normalized segments, hole containment valid, source mapping complete.
- Overall operation result: `needs_review`, because the tolerance policy remains candidate and is not approved for production.

The four cases were independently run through a separate Python worker process, not just an in-process helper call.

## 4. CI verification

GitHub Actions Run #49725257405 — **SUCCESS**:
- G2 regression suite: **83/83 PASS** in 26.531 seconds.
- G1 schema validation: PASS.
- Governance integrity: PASS.
- Recovery integrity: PASS (CRC PASS; 223 source-manifest entries and 64 wheel package files matched).
- Governance unit tests: **30/30 PASS** in 1.149 seconds.
- Named attribution: **25 update logs / 58 changed paths PASS**.

The first worker attempt exposed the mapping cardinality defect. The corrected per-chord adapter passed the subsequent complete CI run; no G0 generator was invoked and no G0/G1 frozen assets or schemas were changed.

## 5. Explicit limits and remaining G2 blockers

G2-07 is a diagnostic native-boundary runtime, not the production generation runtime.

Still NOT VERIFIED:
1. **Production tolerance policy:** all nine fields remain `candidate_not_approved`; no candidate is silently promoted.
2. **120 m² original CAD provenance:** the archived 120 m² seed23 geometry/report/DXF exists, but the original CAD input entities/spans and source SHA are absent. The four native CAD samples do not replace that exact source.
3. **Real supplier stock data:** no verified supplier specification/document is available. A 1200×600 2D design constraint alone is not a full stock specification. The frozen G1 `evaluate_piece_fit` stock schema requires a positive `height_mm`; no dummy thickness or vendor identity is invented.
4. **Production generation runtime:** this worker supports boundary validation only. It deliberately does not advertise `generate` and does not invoke the G0 generator.

3D cutting and batch nesting belong to G5, not G2; they are not used as G2 acceptance criteria.

## 6. Disposition

- **G2-07: DONE / PASS**, within the fixed native CAD diagnostic boundary-validation scope.
- **G2 overall: NOT VERIFIED.**
- **G3: BLOCKED.**
- Do not repeat G2-07 tests without a relevant code change. Continue G2 by closing the precision, original 120 m² source, real stock specification and production G0→G1 generation-runtime gates.


## 7. Worker-side native CAD re-evaluation hardening (2026-12-16)

A code review of the actual worker revealed an important trust-boundary gap: the request builder independently reopened the native CAD source, but the worker itself only validated client-supplied source mappings and chord-error fields. That was insufficient to claim that the runtime independently verified the immutable source.

The worker has now been hardened for complete mappings:
- Resolve `source_asset_sha256` only through the immutable `curve-members.json` catalogue.
- Reopen the exact original DXF bytes from the archived ZIP and re-check the source SHA against both the catalogue and archived G0 geometry.
- Independently re-evaluate native entities/spans/parameter intervals and 257-sample chord errors; rebuild per-chord G1 source mappings.
- JCS-compare source SHA, units, affine transform, source entities, source spans and every region/mapping against the submitted payload.
- Unknown source hashes or any mismatch return a correlated failed terminal. Incomplete mappings remain `needs_review`.

Two adversarial tests re-hash a modified request after changing a chord-error value or affine transform. The worker must still reject both because the payload no longer matches the immutable original CAD source. Capabilities now reports worker-side native curve re-evaluation as supported, with the resolver explicitly limited to the four archived diagnostic fixtures.

**CI for this hardening is pending.** The prior G2-07 PASS remains valid for its original scope but does not retroactively validate this new worker-side trust-boundary change. G2-07's final status will be updated only after current-head CI succeeds. This does not implement general project asset resolution or production generation.


## 8. Capabilities result schema correction (2026-12-16)

The first worker-side re-evaluation hardening CI run, [#49732925891](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49732925891), ran 102 G2 tests and reported one failure in `test_capabilities_does_not_advertise_generation`. The worker placed the descriptive string `immutable_g0_live_region_fixtures_only` inside G1 `feature_flags`. The frozen G1 `capabilitiesResult` contract permits boolean feature-flag values only, so the worker returned a correlated failed terminal and the lifecycle correctly rejected the expectation of completion.

Correction (G1 schema remains unchanged):
- `feature_flags.native_source_resolver` is now the boolean `true`.
- The resolver's exact scope is reported under `limits.native_source_resolver_scope`, where descriptive values are permitted.
- The regression now checks both the boolean capability and the explicit fixture-only scope.

The two adversarial source-re-evaluation tests and the other 101 tests passed in the failed run. This correction is awaiting a new full-head CI result. G2-07 hardening is not marked PASS until that run succeeds.


## 9. Current-head worker trust-boundary correction verified

GitHub Actions Run #49738463295 on commit `bfad61b688a6f5bdd53c806fcfc6cdd643e55fce` completed **SUCCESS**:
- G2 regression suite: **102/102 PASS** in 81.510 seconds.
- G1 schema validation: PASS.
- Governance integrity: PASS.
- Recovery integrity: PASS.
- Governance tests: **30/30 PASS** in 2.826 seconds.
- Named attribution: **39 update logs / 81 changed paths PASS**.

The only failure in the preceding Run #49732925891 was the capabilities schema mismatch: a descriptive resolver scope string had been placed in the boolean-only `feature_flags` object. The correction stores `native_source_resolver=true` in `feature_flags` and keeps the exact fixture-only resolver scope under `limits`. The two adversarial re-hashed chord-error/transform tampering tests pass on the current head.

**G2-07 worker-side source re-evaluation hardening: PASS.** This closes only the fixed-fixture worker trust-boundary scope. It does not make the resolver general-purpose or promote candidate tolerances.

## 10. G2-11 generation runtime implementation started

The local G1 worker now advertises a narrowly bounded diagnostic `generate` operation. It is restricted to the immutable ARC CAD source, style A, seed 43, 38 pieces and the 1170×570 historical diagnostic net. It invokes the existing G0 `curve_trial.py --worker` entry directly once, without the seed-recovery wrapper, and rejects alternate sources/styles/seeds/counts or production requests before generator invocation.

The new G0→G1 result adapter splits each native boundary polyline into the exact per-chord G1 boundary segments referenced by the source mappings. It creates canonical boundary chord nodes, preserves face-cycle orientation, derives per-face grade and G0 `circular_edges` metrics using the archived G0 helpers, and binds `input_binding.request_sha256` to the actual RFC 8785 request-envelope digest.

The first G2-11 full-head CI run is pending. No generation result, G2-11 PASS or G2 overall PASS is claimed until the fixed generator execution, G1 result schema/topology checks and uploaded evidence artifact are verified.

## 11. G2-11 first CI failure — generation schema routing

Run #49741107274 reached the G2 regression suite and failed only at the new G2-11 worker setup. The runtime attempted to resolve a nonexistent `generateRequest` definition from `operation-payloads.schema.json`; the frozen G1 contract stores generation request/result definitions in the dedicated `generation-request.schema.json` and `generation-result.schema.json` files. The worker failed closed before generator invocation (`generator_invoked=false`). No G0 generator execution or G1 generated result is claimed from this run.

The dispatcher has been corrected to validate `generate` against those two dedicated frozen schemas. The G1 schemas themselves remain unchanged. A new full-head CI run is required before G2-11 can pass.


## 13. G2-11 fixed G0 generation — source-only request and boundary reconciliation

The G2-11 fixed diagnostic worker is restricted to the original ARC source SHA, style A, seed 43, 38 pieces, historical 1170×570 mm diagnostic net and one direct G0 `--worker` invocation. It never retries or promotes production status.

Three CI attempts clarified the integration boundary:
- Run #49741107274 failed closed before generator invocation because generation payloads use dedicated frozen G1 schemas, not the generic operation-payload selector.
- Run #49741563100 invoked G0 once and passed its local quality gate, but exposed a bad assumption: the G1 request had been built from archived G0 edge segmentation (144 mappings), while fresh G0 output had 142 boundary chords.
- Run #49741752559 repeated that same old path on commit `f1d5952`; it predates the source-only boundary correction and is not evidence against the new implementation.

The corrected G1 request boundary is rebuilt from the original native CAD entities/spans, with a worker-derived project-local origin and transform. Fresh G0 boundary intervals are mapped onto request mappings; mappings may be split at face contacts, but every source parameter interval must be covered exactly once.

A separate G1 geometry copy is reconciled to the exact request ring. Boundary contact nodes are moved to the request chord at their native source parameters, all incident shared-seam endpoints are updated by the same canonical node ID, and boundary edges are rebuilt from the request chord pieces. The maximum movement is bounded by the request chord-error tolerance. Original G0 geometry/report/DXF remain unchanged and are archived separately from `g1-reconciled-geometry.json`.

This retains the frozen G1 (10^{-5},mathrm{mm}^2) area-conservation threshold instead of weakening it to accommodate independently sampled boundary polylines. Full G1 schema, source-mapping, face-cycle, shared-seam, overlap/coverage/area and request-digest checks are required. The source-only reconciliation implementation is awaiting its first full-head CI run. G2-11 and overall G2 remain NOT VERIFIED; G3 remains BLOCKED.


## 14. G2-11 first full source-only boundary reconciliation — run #49745858603

Run [#49745858603](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49745858603) on commit `ca282821736e3427704006063d12dd5b50b304b2` proved the source-only request boundary and exact request-ring reconciliation in a real one-shot G0 execution:
- G0 invoked once, return code 0, local pass; 38 faces, 90 shared seams, 29 boundary edges.
- 123 immutable source-only request mappings were covered by 144 result boundary segments.
- G1 result schema and internal topology validation passed.
- 29 boundary nodes/edges reconciled; 21 incident shared-seam endpoints updated by canonical node ID; max movement 0.009892469947861846 mm ≤ 0.01 mm.
- Independent Shapely reconstruction of the result artifact found 38 valid faces, zero overlap/gap/outside area, and face area sum 5,985,493.793577252 mm² against request-region area 5,985,493.793577251 mm².

The full 112-test suite had two failures, both at the strict source-mapping chord-error comparison. Three LINE segments had computed distances between 1.16e-12 and 2.05e-12 mm while the mathematically exact mapping bound was 0.0 mm. This is floating-point distance noise. A numerical representation floor of 1e-10 mm is now applied only to computed values below that floor; no geometric tolerance, candidate policy, schema or G0 source is changed. The next full-head CI run must verify this correction.

Artifact ID `16975225155`, ZIP SHA-256 `6f44e2a6306bed673d421d967a77b8094e79295708631785af884764e8ec3135`. The manifest and exact file hashes are archived in the G2-11 failed-runs record. G2-11 and overall G2 remain NOT VERIFIED; G3 remains BLOCKED.


## 15. G2-11 fixed ARC G0→G1 diagnostic integration — DONE/PASS

GitHub Actions [Run #49746629226](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49746629226), commit `b01f3ce479a7c36824ff6cc10e12388df52ee45d`, completed SUCCESS:
- G2 regression 112/112 PASS; G1 schema and full semantic/source-mapping checks PASS.
- G0 fixed ARC/style A/seed43/38-piece run invoked once and passed its local gate.
- 123 source-only request mappings were covered by 144 result segments.
- 38 faces, 90 unique two-sided seams, 29 boundary edges/nodes; 21 shared-seam endpoints updated by canonical node ID.
- Maximum boundary node movement 0.009892469947861846 mm, within the 0.01 mm candidate chord-error bound.
- RFC 8785 request/result binding PASS.
- Governance integrity, recovery integrity, 30/30 governance tests and attribution 44 logs/101 paths PASS.

The exact run artifact is ID `16974357412`, SHA-256 `5b85c472ceeb6fa181283eaae47a1e6f4270439b9593071bc418479efeebcc78`; see the G2-11 PASS-RUNS manifest.

G2-11 is a fixed diagnostic integration PASS only. Overall G2 remains NOT VERIFIED. Next G2-12 extends the same frozen G0→G1 diagnostic path to SPLINE/bulge/hole fixtures, one invocation each, fixed seed 43, style A and the G2-10 derived counts. No ABCDE regeneration, seed scan or G0 edits.
