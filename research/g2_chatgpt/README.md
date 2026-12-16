# G2-01 — G0 baseline adapter and provenance audit

This is a **read-only bridge diagnostic**. It does not invoke the generator, mutate G0 outputs, learn a style, compare A–E, or create a new paving layout.

## What it checks

- Reads the already-accepted 120m² A seed-23 geometry/report and reconstructs the face cycles from the archived unique edges.
- Verifies one physical seam object per shared edge, exactly two adjacent owners, opposite face traversal, closed simple faces, boundary closure, area coverage, overlap and per-face area readback.
- Does not trust G0's legacy node numbers as globally unique: the 120m² record reuses legacy IDs 760 and 761 for distinct coordinates. The adapter derives canonical node IDs from exact endpoint coordinates (no snapping/no geometry edits) and records the collision.
- Explicitly rejects the 120m² geometry as a full G1 source-boundary request because that geometry JSON does not contain source_entities/source_spans/source_interval. It remains usable as a topology/DXF baseline; no source provenance is invented.
- Converts existing G0-LIVE-REGION A seed-43 ARC, SPLINE, bulge and hole fixture metadata into the G1 boundary request structure. These are existing boundary-mapping fixtures, not style/visual tests and not new generation runs.
- Builds a clearly marked synthetic rectangle source fixture (not the original user CAD) for the archived 120m² A output, then converts the archived G0 faces/seams/boundary segments into a schema-valid G1 diagnostic result. All design/fabrication/delivery QA gates remain NOT VERIFIED.
- Validates the diagnostic request against the frozen G1 generation-request schema. The request remains diagnostic-only; the chord-error value is a recorded upper bound from the G0 report, not a claim that this adapter has independently re-evaluated the native CAD curve.

## Run

From repository root:

```bash
python3 -m unittest discover -s research/g2_chatgpt -v
```

Dependencies are the existing governance CI pins: Python 3.12, Shapely 2.1.2 and jsonschema 4.24.0.

## Limits
- The synthetic rectangle source exists only to test G1 request/result topology binding; it does not recover or claim the original source CAD provenance.

- No native CAD file is reopened by this adapter yet; exact native curve evaluation and measured chord error are G2-04.
- No production tolerance policy is approved here.
- No per-face result is promoted to G1 production result; this package is the G2-01 boundary/topology bridge.
- No G0 generator code or frozen asset is changed.


## G2-05 — Fabrication stock request/result binding

Run:

```bash
python3 -m unittest research.g2_chatgpt.test_fabrication_binding -v
```

The diagnostic adapter validates RFC 8785 request/result correlation for generation, piece-fit, 3D-cut, batch-nesting and validate-fabrication operations. It checks stock specification completeness, four simultaneous core stone limits, vendor evidence sidecar, usable dimensions, kerf/allowance consistency, thickness/directions, inventory echoes and sub-gate consistency. Unknown vendor data and unsupported neck-width evidence remain NOT VERIFIED; it does not run a cutting engine or nesting optimizer.

G1 schema gaps are reported by `g1_fabrication_schema_gaps()`: generation StockSpec lacks `usable_outline`; generation result does not separately echo fabrication spec revision (the request hash binds it); validate-fabrication result lacks a dedicated vendor-data gate; piece-fit result lacks a separate neck-width metric. No G1 schema or G0 frozen assets are changed.

G2-05 CI: Run #49715515754 — 49/49 G2 tests, 30/30 governance tests, schema/governance/recovery/attribution PASS. Positive supplier evidence in tests is synthetic only. Real supplier data and production runtime remain NOT VERIFIED.


## G2-06 — Integrated regression

Run the complete G2 regression suite (includes the fixed G2-06 integration checks):

```bash
python3 -m unittest discover -s research/g2_chatgpt -v
```

Run only the G2-06 integration layer:

```bash
python3 -m unittest research.g2_chatgpt.test_g2_integrated_regression -v
```

The integrated layer combines the frozen 120m² G0 topology, fail-closed provenance, G1 diagnostic semantic conversion, four original native CAD readbacks, the 12-policy precision evidence, RFC 8785 generation binding, stock/stone-limit/spec-revision binding, and fabrication gate non-promotion. It reads existing archived fixtures only. It does not invoke the generator, create paving, regenerate ABCDE, modify G0/G1 frozen assets, or approve candidate production tolerances.

Synthetic boundary and vendor fixtures remain diagnostic/test-only. A passing test suite does not establish a production runtime, real supplier verification, 3D cutting, batch nesting, arbitrary customer CAD compatibility, or user visual acceptance. See `development/records/G2-CHATGPT/G2-06-INTEGRATED-REGRESSION-REPORT.md`.


### G2-06 asynchronous job lifecycle guard

The G1 transport schemas define accepted acknowledgements, progress events, completed results, failed/cancelled error envelopes and a separate cancel operation. G2-06 adds `job_lifecycle.py` as a receiver-side diagnostic guard for those message semantics. It verifies JCS request digest and identity binding, accepted job ID, event correlation, duplicate-start rejection, exactly-one terminal, no post-terminal events, asynchronous terminal job ID, and the separate cancel request/acknowledgement. A cancel acknowledgement never substitutes for the original job's terminal message.

Run:

```bash
python3 -m unittest research.g2_chatgpt.test_g2_job_lifecycle -v
```

This validates the G1 message lifecycle contract only. It does not claim that a production worker process, queue, cancellation checkpoint, or geometry runtime has been deployed.


## G2 native CAD → G1 boundary runtime (production-gap closure work)

`native_boundary_runtime.py` is a local NDJSON worker for the frozen G1 `capabilities` and `validate_boundary` operations. For complete source mappings, the worker now reopens the exact hash-pinned original DXF from the immutable G0-LIVE-REGION ZIP catalogue, independently re-evaluates native entities/spans/parameter intervals/chord errors, rebuilds the expected G1 mapping and JCS-compares the source SHA, units, transform, entity/span catalogues and complete region mappings. Unknown source hashes or forged mappings fail closed. It then runs Shapely boundary/hole validation and returns a schema-valid result or explicit failed terminal. G2-11 adds a narrowly scoped `generate` operation for one fixed diagnostic case only (ARC / style A / seed 43 / 38 pieces / historical 1170×570 net / one attempt). It invokes the archived `curve_trial.py --worker` entry exactly once, independently rebuilds native source mappings, and converts the actual G0 geometry/report into a G1 generation-result. Other sources, styles, seeds, counts, or production requests fail closed; no retry, style search, or generator modification is allowed.

The fixed integration test loads the four original G0-LIVE-REGION CAD cases (ARC, SPLINE, bulge, hole), rechecks each original source DXF SHA and native curve at 257 samples, audits the corresponding archived G0 face/seam topology, builds a G1 validate_boundary request from the same source mapping, and executes that request through a separate Python worker process.

Run:

```bash
python3 -m unittest research.g2_chatgpt.test_native_boundary_runtime -v
printf '%s\\n' '<one G1 request envelope JSON object>' | python3 research/g2_chatgpt/native_boundary_runtime.py
```

Boundary-validation requests return `needs_review` for the fixed cases because the nine G1 tolerance values remain candidates, not approved production policy. The generate operation is also diagnostic-only: its design, fabrication and delivery QA remain `NOT VERIFIED`, and it does not certify vendor stock or production release. The worker independently reopens and validates original CAD only for the four immutable diagnostic fixtures (ARC/SPLINE/bulge/hole); it is not a general managed-asset resolver. It does not implement single-piece fabrication fit, 3D cutting or batch nesting. Those boundaries are explicit in its capabilities response.


G2-07 native mapping correction: a G0 edge can contain multiple sampled curve vertices, so a single mapping per G0 edge is not enough for the G1 ring-segment contract. `native_curve_audit.audit_case(..., include_chord_mappings=True)` re-evaluates the original source span and returns the exact parameter sequence for each stored vertex plus a 257-sample chord error for every adjacent point pair. `build_g1_boundary_with_native_chords` emits exactly one source mapping per normalized G1 ring segment and verifies full parameter-domain coverage without interpolating parameters.

Validated fixed cases: ARC 144 mappings, SPLINE 311, bulge 237, hole 482. CI Run #49725257405 passed 83/83 G2 tests, G1 schema, governance/recovery integrity, 30/30 governance tests and 25-log/58-path attribution. Results remain diagnostic-only because the candidate tolerance policy is not production-approved and the worker does not implement `generate`.


## G2-08 — archived 120m² single-piece 2D stock-fit revalidation

`piece_fit_audit.py` reconstructs all 761 faces from the frozen `A-120m2-seed23-geometry.json` without running the generator. It re-evaluates each face with the archived deterministic continuous-rotation `exact_stock_fit` helper, compares every raw-stock metric to the stored G0 report, independently rechecks the historical 1170×570 net fixture, and verifies the 200mm effective-width floor.

Run:

```bash
python3 -m unittest research.g2_chatgpt.test_piece_fit_audit -v
```

This is a read-only geometry/2D-fit revalidation, not a production G1 `evaluate_piece_fit` request. The archived 120m² geometry has no original CAD input SHA/entities/spans. The frozen G1 `stockSpec` requires a positive `height_mm`, which the archive does not contain; the adapter therefore refuses to claim G1 piece-fit readiness and does not invent thickness or vendor data.


## G2-09 — native CAD → G1 generate-request binding

`build_native_generation_request(name)` reuses the exact original CAD source SHA, native source entities/spans and per-chord mappings from each fixed G0-LIVE-REGION case to construct a complete G1 `generate` request envelope. The generation payload and engine envelope are validated with JSON Schema `FormatChecker`, including the UUID style-profile ID and original `source_image_sha256`.

This validates the G1 request contract only. The local worker still supports `capabilities` and `validate_boundary`; it explicitly rejects execution of `generate`. No G0 generator is invoked and no generation result is fabricated. The request is diagnostic-only and has no verified vendor stock specification.


## G2-10 — frozen G0 execution preflight (no generator invocation)

`g0_execution_plan.py` prepares a deterministic plan for the frozen G0 native-CAD generator without invoking it. It:
- resolves the original DXF by `source_asset_sha256` from the frozen G0 ZIP archives and re-verifies bytes;
- maps `style.source_image_sha256` to exactly one locked A-E profile and checks the UUIDv5 profile binding;
- derives piece count from the frozen G0 A-E reference area/count table and the actual G1 boundary polygon area;
- uses the 1170×570 historical net only for explicitly diagnostic requests with no stock specification;
- requires production requests to have approved registered tolerance policy and real stock/vendor/height/usable-net inputs; otherwise it fails closed.

Run:

```bash
python3 -m unittest research.g2_chatgpt.test_g0_execution_plan -v
```

The planner returns `generator_invoked=false`; it is a preflight contract only. The production G0 execution worker and G1 generation-result conversion remain the next G2 work.


### Worker-side native source integrity (G2-07 hardening)

Complete mappings are no longer trusted solely because the client supplied a valid request hash. The worker resolves the source SHA through the frozen catalogue, reopens the exact archived DXF bytes, independently regenerates native source entities/spans/parameter intervals/chord errors and the full G1 mapping, then compares the submitted source binding using RFC 8785 JCS.

Two adversarial tests alter a chord-error value or affine transform and recompute the outer request digest. The worker must still reject both with a correlated failed terminal. Incomplete mappings remain `needs_review`. The source resolver is fixed to the four archived diagnostic CAD fixtures only; this is not a production managed-asset store.

Run the full G2 suite in CI; no PASS is claimed for this hardening until the current PR head's checks complete.


## G2-11 — one fixed G0 diagnostic generation and actual G1 result conversion

`g0_generation_runtime.py` is called by the local G1 transport worker for one strictly bounded run:
- Original ARC CAD bytes resolved from the immutable G0 archive by SHA-256.
- Style A, seed 43, 38 pieces, historical diagnostic net 1170×570 mm.
- Direct `curve_trial.py --worker` invocation exactly once; no seed recovery or alternate attempts.
- Worker-side CAD source re-open and native source-span re-evaluation; 257-sample chord error per generated boundary chord.
- G0 face grades and the G0 `circular_edges` counter are recomputed with the same archived G0 helpers before G1 result conversion.
- Every native boundary chord becomes one G1 boundary segment with a source-mapping ID; G1 face cycles reference the split segments with correct orientation.
- RFC 8785 request digest, G1 result schema, result-envelope correlation and topology semantics are checked.

The CI test stores the actual source DXF, G0 geometry/report/DXF, G1 request/result/envelope, job messages, source manifest and SHA-256 output index as a workflow artifact named `G2-11-ARC-seed43-<commit>`. The DXF preview image is not used as a visual acceptance reference. All production QA gates remain `NOT VERIFIED`; the historical net is not a vendor specification, and candidate tolerances are not promoted.

Run the focused integration test:

```bash
python3 -m unittest research.g2_chatgpt.test_g0_generation_runtime -v
```

The fixed-run integration is included in the full G2 CI suite. Current G2-11 status is pending the first full-head CI execution; see `development/records/G2-CHATGPT/G2-11-FIXED-G0-GENERATION-REPORT.md`.


## G2-11 — fixed native-CAD diagnostic generation and G1 result conversion

The G1 worker exposes `generate` only for one fixed diagnostic case: original ARC CAD SHA, style A, seed 43, 38 pieces, historical 1170×570 mm net and one direct `curve_trial.py --worker` invocation. It does not retry, scan seeds, alter G0, or claim production release.

The immutable G1 request boundary is reconstructed from the original CAD entities and native source spans alone. The worker reopens the same source bytes and independently rebuilds the boundary, affine source-to-project transform and per-chord mappings. Fresh G0 boundary intervals are intersected with the request mappings; a request mapping may be split at G0 face contacts, but every mapping interval must be covered exactly once.

The G0 generator and the source-only G1 request can use different chord subdivisions even though both approximate the same original CAD curve. To prevent that harmless subdivision difference from becoming a false area-conservation failure, the G1 adapter reconciles the generated outer boundary to the exact immutable request ring:
- each generated boundary contact node is mapped to the corresponding request-ring chord point at its native source parameter;
- every incident shared seam endpoint is moved through the same canonical G0 node ID;
- each boundary edge is rebuilt from the request-ring chord pieces;
- the maximum node movement must stay within the request's curve-approximation chord-error tolerance;
- original G0 geometry/report/DXF remain untouched and are retained separately from `g1-reconciled-geometry.json`.

The result is rejected if native source intervals, request mappings, boundary nodes, face cycles, shared seams, area coverage, or result-envelope digest do not reconcile. Full G1 schema and semantic checks run against the reconciled geometry. The reconciliation is a bounded adapter operation, not a modification to the frozen G0 generator.

The first two integration attempts exposed, in order, a dedicated-schema routing omission and an invalid dependency on archived G0 edge segmentation. Run #49741752559 repeated the old mapping failure on commit `f1d5952`; it predates the source-only mapping and boundary-reconciliation changes now prepared for the next head. The exact CI artifact is retained by GitHub Actions (artifact ID `16972922122`, SHA-256 `9c394e096dffca65825c9f85fc17e7528cf04b560d7e644537440d6529a9caf4`). Its generated preview image is diagnostic output only and is not a visual acceptance reference.

Current status: implementation prepared; next full-head CI must prove the complete G0→G1 path. G2-11 and overall G2 remain NOT VERIFIED until that run and its evidence are inspected. Production QA remains NOT VERIFIED.


### G2-11 CI run #49745858603 — geometry reconciliation passed; numerical line-error floor found

The first full run of source-only mapping and request-ring reconciliation constructed a schema-valid G1 result. The original G0 run passed, all 29 external boundary edges were rebuilt to the immutable request ring, and all shared seam endpoints at boundary nodes were updated by canonical node ID. Maximum movement was 0.00989247 mm, below the 0.01 mm candidate chord-error bound. The result contained 38 faces, 90 unique two-sided seams and 144 boundary result segments.

The full G1 source-mapping validator rejected three straight-line result segments because GEOS returned numerical distances of approximately (1.16	imes10^{-12}) to (2.05	imes10^{-12}) mm while the exact straight-line request mapping bound was zero. This is floating-point representation noise, not a geometric discrepancy. The runtime now normalizes only measured chord errors at or below (10^{-10}) mm to exact zero. It does not change any geometry, tolerance-policy value or G1 schema. A regression assertion requires LINE result error to equal exactly zero.

Independent inspection of the CI artifact reconstructed all 38 face polygons: all valid; sum/union area 5,985,493.793577252 mm²; request-region area 5,985,493.793577251 mm²; overlap, uncovered and outside areas all zero. This is an independent artifact check, not a CI PASS. Full-head CI must rerun after the numerical-floor correction before G2-11 can pass.
