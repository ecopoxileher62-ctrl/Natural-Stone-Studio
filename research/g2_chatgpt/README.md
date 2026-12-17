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

`native_boundary_runtime.py` is a local NDJSON worker for the frozen G1 `capabilities`, `validate_boundary` and diagnostic `generate` operations. For complete source mappings, the worker reopens the exact hash-pinned original DXF from the immutable G0-LIVE-REGION ZIP catalogue, independently re-evaluates native entities/spans/parameter intervals/chord errors, rebuilds the expected G1 mapping and JCS-compares the source SHA, units, transform, entity/span catalogues and complete region mappings. Unknown source hashes or forged mappings fail closed. It then runs Shapely boundary/hole validation and returns a schema-valid result or explicit failed terminal. G2-11 remains restricted to the single ARC / style A / seed 43 / 38-piece / 1170×570 mm diagnostic case. G2-12 adds only the four frozen ARC/SPLINE/bulge/hole source hashes, style A, seed 43, deterministic preflight counts 38/37/39/39 and the same diagnostic net. Each accepted request invokes the archived `curve_trial.py --worker` entry exactly once, independently rebuilds native source mappings, and converts actual G0 geometry/report into a G1 generation-result. Other sources, styles, seeds, counts, task scopes or production requests fail closed; no retry, seed search, style matrix or G0 modification is allowed.

The fixed integration test loads the four original G0-LIVE-REGION CAD cases (ARC, SPLINE, bulge, hole), rechecks each original source DXF SHA and native curve at 257 samples, audits the corresponding archived G0 face/seam topology, builds a G1 validate_boundary request from the same source mapping, and executes that request through a separate Python worker process.

Run:

```bash
python3 -m unittest research.g2_chatgpt.test_native_boundary_runtime -v
printf '%s\\n' '<one G1 request envelope JSON object>' | python3 research/g2_chatgpt/native_boundary_runtime.py
```

Boundary-validation requests return `needs_review` for the fixed cases because the nine G1 tolerance values remain candidates, not approved production policy. The generate operation is diagnostic-only: its design, fabrication and delivery QA remain `NOT VERIFIED`, and it does not certify vendor stock or production release. G2-12 is limited to the four frozen fixtures; it is not a general customer-CAD asset resolver. The worker independently reopens and validates original CAD only for the four immutable diagnostic fixtures (ARC/SPLINE/bulge/hole); it is not a general managed-asset resolver. It does not implement single-piece fabrication fit, 3D cutting or batch nesting. Those boundaries are explicit in its capabilities response.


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


## G2-11 — fixed ARC native-CAD diagnostic generation and G1 result conversion (PASS)

The G1 worker supports one strictly bounded diagnostic case: original ARC CAD SHA `c70e1f0f650975ea86ce1889e54f1e3fc47b80bfed29128f61f711940ffa8837`, style A, seed 43, 38 pieces, historical 1170×570 mm diagnostic net. It invokes the frozen `curve_trial.py --worker` entry exactly once; no retry, seed search, G0 source edit or production fallback.

The request boundary is rebuilt from the original native CAD source only. Fresh G0 boundary intervals are mapped onto immutable request chords, result segments may split at generated face contacts, and every request mapping interval must be covered exactly once. The G1 adapter reconciles boundary contacts to the exact request ring through canonical node IDs and updates all incident shared-seam endpoints. Original G0 geometry/report/DXF are preserved separately from `g1-reconciled-geometry.json`.

**Final CI:** [Run #49746629226](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49746629226) on commit `b01f3ce479a7c36824ff6cc10e12388df52ee45d` completed SUCCESS:
- G2 regression 112/112 PASS.
- G1 schema, full semantic/source-mapping checks and request digest binding PASS.
- G0 invoked once, return code 0, local quality gate PASS.
- 38 faces, 90 unique two-sided shared seams, 29 boundary edges, 29 reconciled boundary nodes.
- 21 shared-seam endpoints updated by canonical node ID.
- Maximum boundary-node movement 0.009892469947861846 mm, below the 0.01 mm candidate chord-error bound.
- Governance integrity and recovery integrity PASS; governance tests 30/30 PASS; named attribution 44 logs / 101 changed paths PASS.

Evidence artifact: [16974357412](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49746629226/artifacts/16974357412), ZIP SHA-256 `5b85c472ceeb6fa181283eaae47a1e6f4270439b9593071bc418479efeebcc78`. Per-file hashes are stored in `development/records/G2-CHATGPT/G2-11-PASS-RUNS/49746629226/artifact-manifest.json`.

**Scope limit:** G2-11 is PASS for this fixed ARC diagnostic only. It does not establish arbitrary customer CAD generation, visual acceptance, production tolerance approval, supplier certification or production release. Production design/fabrication/delivery QA remain NOT VERIFIED. Overall G2 remains NOT VERIFIED.


## G2-12 — four-fixture native CAD diagnostic generation (FUNCTIONAL PASS; attribution correction pending)

The runtime scope is extended without changing G0: hash-pinned ARC/SPLINE/bulge/hole only, style A, seed 43, G2-10 preflight counts 38/37/39/39 and historical 1170×570 mm diagnostic net. G2-11 remains ARC-only. The G2-12 harness runs all four fixtures once each, continues after an individual failure, validates source-only request reconstruction, boundary reconciliation, G1 schema/semantics/source mappings/topology/JCS, exactly-one terminal lifecycle and per-file hashes, and preserves a separate artifact for each fixture.

Optimized full-head CI Run #49755082597 ran 119 tests and **119/119 passed**. ARC, SPLINE, bulge and hole all passed G0→G1. The source-only request chords all met the 0.005 mm target; maximum boundary-node movements were 0.004928/0.002331/0.004626/0.002998 mm, all below 0.01 mm. G1 schema/semantics/source mapping/JCS, governance integrity, recovery integrity and governance tests 30/30 all passed. Four artifacts and SHA records are archived under `G2-12-PASS-RUNS/49755082597/`.

The only failing workflow step was the attribution audit: five historical evidence paths were missing from previous update-log file lists. A new named correction log is being added for those paths; historical logs remain unchanged. After that correction, the full workflow is rerun. G2-12 functional diagnostic generation is PASS; overall G2 remains NOT VERIFIED. See `development/records/G2-CHATGPT/G2-12-MULTI-FIXTURE-GENERATION-REPORT.md` and the pass-run artifact directory.

## 120m² source provenance recovery — partial, not a substitute

A separate M9-07 12000×10000 mm rectangular source CAD was recovered from the 2026-12-08 handoff archive and its boundary exactly matches the corresponding frozen-baseline output. It is not the original CAD for the archived A-120m2-seed23 output (16766×7153 mm dimensions). That specific original input remains NOT RECOVERED. See `development/records/G2-CHATGPT/G2-12-120M2-SOURCE-PROVENANCE-AUDIT.md` and the structured JSON audit.

Production tolerance approval, original A-120m2-seed23 CAD provenance and real vendor stock/height evidence remain open. Overall G2 is NOT VERIFIED; G3 remains BLOCKED.


## G2-12 final full-workflow PASS — Run #49756121762

The attribution correction was rerun through the complete workflow on commit `e6690c8f564fd48961105bf8815ac60fbdbf4487`. Result: G2 regression 119/119 PASS; all four fixed native CAD G0→G1 diagnostic cases passed; G1 schema/semantics/source mapping/JCS PASS; governance integrity and recovery integrity PASS; governance tests 30/30 PASS; attribution 49 named update logs / 120 changed paths PASS. Five artifacts (G2-11 ARC plus G2-12 ARC/SPLINE/bulge/hole) are indexed with exact ZIP hashes in `development/records/G2-CHATGPT/G2-12-PASS-RUNS/49756121762/artifact-manifest.json`.

G2-12 is DONE/PASS for this bounded diagnostic matrix. Overall G2 remains NOT VERIFIED: production tolerances remain candidate/not approved, A-120m2-seed23 original CAD remains NOT RECOVERED, and real vendor stock/height evidence is missing. G3 remains BLOCKED.


## G2-13A/B production evidence work

- G2-13A cross-fixture precision audit is complete: all 153 generated faces across ARC/SPLINE/bulge/hole are within 5–8 genuine effective edges; node endpoint residuals are zero; max chord error and boundary-node displacement are each below 0.005 mm; no four-way/near-four-way junctions. All nine tolerance values remain candidate/not approved.
- G2-13B supplier evidence search found no real vendor-issued stock specification or positive height/usable-dimension evidence. Historical 1200×600 2D checks and 1170×570 diagnostic net are not vendor specifications.
- The 2026-12-08 handoff archive's full 32-DXF sweep found no original source matching the A-120m2-seed23 16766×7153 mm generated output. Its original CAD remains NOT RECOVERED.

Reports: `G2-13A-FOUR-FIXTURE-PRECISION-AUDIT.md/.json`, `G2-13B-VENDOR-STOCK-EVIDENCE-AUDIT.md/.json`. Overall G2 remains NOT VERIFIED; G3 remains BLOCKED.

## G2-13E — production fail-closed and supplier document bytes

The vendor-evidence adapter now requires the exact resolved source-document bytes in addition to metadata. A syntactically valid SHA-256 and `nss-asset://` URI alone cannot produce vendor-data PASS; the supplied bytes must be nonempty and hash exactly to `source_document_sha256`. Use a trusted asset resolver to obtain those bytes. Synthetic evidence remains test-only and does not prove supplier authenticity.

Focused command:

```bash
python -m unittest research.g2_chatgpt.test_g2_13e_fail_closed research.g2_chatgpt.test_fabrication_binding -v
```

No G1 schema change, no G0 generator invocation, no ABCDE rerun. The approved production tolerance registry remains empty and the execution plan always blocks supplier-document promotion until real external evidence is verified.
