# G2-11 — Fixed G0 diagnostic generation and G1 result conversion

Date: 2026-12-16  
Owner: ChatGPT / Chat  
Issue: #61  
PR: #70  
Branch: `chatgpt/g2-core-20261216-r2`  
Base implementation commit: `bfad61b688a6f5bdd53c806fcfc6cdd643e55fce`

Status: **IMPLEMENTED — WAITING FOR FIRST FULL-HEAD CI EXECUTION. No G2-11 PASS is claimed yet.**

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
