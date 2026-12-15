# G1 Engine Port API — Draft v1.0

## 1. Purpose and boundary
This API is the only supported boundary between the desktop application and the geometry engine. Codex-led G2 experiments and Codex-led G3 implementation share it; WorkBuddy uses the contract only for Codex-delegated support components. The application owns user interaction, project persistence, CAD presentation, command history, numbering registry, detail-sheet layout, statistics presentation and export orchestration. The engine owns canonical geometry/topology, style-conditioned synthesis, generation-stage constraints and machine diagnostics. It must not import UI, CAD canvas, project database or sheet-layout code.

Default runtime is a local worker process, not a network service. Use versioned JSON messages over a replaceable adapter; newline-delimited JSON over standard input/output is the initial transport proposal. Standard output is protocol-only; diagnostic logs go to standard error. An in-process adapter may be used for unit tests but must implement the same contract.

## 2. Common request envelope
Every request includes protocol_version, request_id, operation, request_sha256 and payload. request_id is unique; the digest is defined in §2.1. Long operations return job_id and emit progress events. The application may cancel a job; cancellation must stop at a safe checkpoint and preserve diagnostic state.

Supported operations:
- capabilities
- analyze_reference
- validate_boundary
- generate
- edit
- validate_design
- validate_fabrication
- evaluate_piece_fit
- evaluate_3d_cut
- nest_batch
- replay
- cancel (control request; payload identifies job_id and cancellation intent)

## 2.1 Immutable request digest and receiver-side binding

Every request envelope carries `request_sha256`. It is SHA-256 over UTF-8 bytes of the RFC 8785 JSON Canonicalization Scheme (JCS) serialization of the complete request envelope after removing only the `request_sha256` member. The digest therefore covers protocol version, request ID, operation and complete payload. The request ID is assigned before hashing and is immutable after dispatch.

The application persists the exact request envelope and digest before dispatch. Accepted acknowledgements, progress events, completed results and error/cancellation envelopes echo the same request ID, operation and digest. The receiver retrieves the immutable registered request, recomputes its digest using RFC 8785 JCS and rejects a mismatch. A valid-looking 64-character digest is not proof of correlation.

For `generate`, the result additionally echoes project ID/revision, boundary revision/source asset SHA, source-to-project transform ID, style profile ID/version/source image SHA, seed, grade mode and complete tolerance-policy identity/status/effective values. The receiver compares every field to the registered request before accepting the result. Async messages must also match the stored request-ID-to-job-ID binding. A cancel command has its own digest and does not replace the original job's terminal result.

## 2.2 Native CAD source mapping

The generation request carries source entity handle/type/layer records, source spans (span index, handle, part, curve kind and native parameter domain), a stable source-to-project affine transform ID/3×3 matrix, and exactly one directed source mapping for every normalized outer-ring/hole-ring edge. Each mapping identifies ring role/index, segment index, source span, native parameter start/end, direction and measured chord error. This aligns with G0's `source_entities`, `spans[{handle,part,kind,interval}]` and boundary-edge `source_interval=[span_index,t0,t1]` representation.

Each result BoundarySegment retains source_mapping_id, source span index, exact directed parameter sub-interval, transform ID and chord-error value. Split output segments must partition the request mapping interval exactly once. The CAD adapter must reopen the immutable source asset by SHA, resolve the original entity and part, evaluate the native curve, apply the stored transform and independently verify endpoints/chord error. Schema PASS does not equal native CAD round-trip PASS.

## 3. analyze_reference
Input: immutable project asset ID, managed asset URI, exact source SHA-256, media type, optional analysis ROI only when explicitly supplied, and analysis/profile schema version.
Output: versioned StyleProfile containing contour/shape descriptors, area/size distribution, edge-count distribution, orientation distribution, seam curvature/line-type descriptors, adjacency/packing descriptors, density/rhythm and boundary-style descriptors. Must echo source SHA. It may return low-confidence/unsupported regions; it must not fabricate missing source pixels or substitute external images.

## 4. validate_boundary
Input: normalized regions in mm/project-local XY, outer rings and holes (including obstacles); the same source entity/span/transform/ring-mapping structure as generate (§2.2), with the full tolerance policy. Invalid raw CAD or incomplete native mapping is diagnosed at import and blocks generation; a boundary-validation result may report invalid/needs_review and partial/missing source mapping.
Output: per-region validity, closure/self-intersection/duplicate/overlap/orientation diagnostics, hole containment, tiny-space warnings and source mapping. A severe invalid boundary blocks production generation; no silent source mutation. Normalization is a derivative and the original CAD remains immutable.

## 5. generate
Input: project/revision, boundary revision, one style profile and source image SHA, explicit fabrication specification(s), generation parameters including grade_control_mode, hard constraints, seed and tolerance policy. Stock constraints must be part of the generation request and influence layout/synthesis. A geometry-only diagnostic mode may exist for internal experiments, but its result is clearly non-production and fabrication remains NOT VERIFIED.

Output: canonical nodes, unique seams, closed faces, adjacency, classifications, design diagnostics, fabrication diagnostics where inputs suffice, provenance, metrics and artifact references. The result must identify unresolved constraints; never silently drop a failed stone.

## 6. edit
Input: expected project/result revision, expected geometry hash, atomic edit command, target entity IDs and affected-neighbour scope.
Output: new canonical geometry revision, changed entity IDs, affected face IDs, invalidated reports/derived artifacts, and complete before/after hashes. If the expected revision/hash is stale, reject with a conflict; never overwrite newer edits. A shared-seam edit updates every incident face atomically.

## 7. QA and fabrication operations
validate_design checks coverage, overlap, voids, area conservation, closed faces, genuine edge count, prohibited shape/junction/seam conditions, boundary closure and grade statistics.
evaluate_piece_fit checks one stone against each candidate stock's usable 2D cutting face, including permitted rotations/mirrors, actual polygon containment, neck/minimum-width and kerf/allowance constraints. A bounding box alone is insufficient.
evaluate_3d_cut checks thickness/height, cutting direction and available process constraints.
nest_batch checks the whole batch against available stock instances, rotations/orientation, kerf, spacing, stock quantity, waste and utilization.
validate_fabrication aggregates the three distinct sub-results but must preserve each separately. Missing required vendor data yields NOT VERIFIED, not PASS.

## 8. Result and error semantics
Job states: queued, running, completed, failed, cancelled.
Gate states: PASS, FAIL, NOT VERIFIED.
Each issue has stable code, severity, message, affected entity IDs, rule/tolerance version, evidence reference and remediation hint where known.
Each run echoes RFC 8785 request hash, project ID/revision, boundary revision/source asset SHA and transform ID, engine version/build SHA, dependency versions, style-profile version and source SHA, random seed, project/boundary revisions, and the tolerance policy ID, version, status and every effective numeric value. Production generation requires an approved tolerance policy. Candidate or fixture-only policies are permitted only when diagnostic_only=true; such results are non-production and cannot claim design/fabrication PASS.
A failed or cancelled job cannot be marked completed/accepted. Partial geometry may be retained for diagnosis only, with an explicit non-deliverable flag.
Stale job output is stored as history but cannot become current project geometry if its source revision changed while the job was running.

## 9. Progress protocol
The accepted acknowledgement is a separate envelope, not a progress event. Non-terminal events are: job.started, job.progress, job.warning and job.failed_item. Each event includes job_id, request_id, timestamp, stage and message; fraction (0..1) and affected entity IDs are included where meaningful. Events are informational; only a terminal result/error envelope is authoritative. The application must not infer PASS from 100% progress.

## 10. Compatibility and security
Capabilities negotiation precedes generation. Required unsupported capabilities fail before work begins. API major versions change only for breaking changes; additive optional fields are minor-compatible. Unknown required enums are rejected; unknown optional metadata is preserved. File URIs are restricted to managed project assets; no arbitrary shell command or network fetch may be requested by engine payload. Every request/result is persisted with its hash for replay/audit.

## 11. Wire envelope examples
A request line is one JSON object:
{
  "protocol_version": "1.0",
  "request_id": "UUID",
  "operation": "generate",
  "request_sha256": "SHA256_OF_CANONICAL_REQUEST",
  "payload": { "schema_version": "1.0", "...": "operation-specific payload" }
}
A long-running operation first responds:
{
  "protocol_version": "1.0",
  "request_id": "UUID",
  "operation": "generate",
  "request_sha256": "SHA256_OF_CANONICAL_REQUEST",
  "accepted": true,
  "job_id": "UUID",
  "state": "queued"
}
Then emits zero or more non-terminal job events and exactly one terminal envelope: a result envelope with status=completed, or an error envelope with status=failed/cancelled. Do not send a second terminal job event. A synchronous operation such as capabilities may return its result immediately. Correlate the terminal message by its original request_id. After an accepted acknowledgement, every subsequent event and terminal result/error must carry the exact registered job_id; missing or mismatched job_id is rejected. A synchronous terminal response has no unregistered job_id. The receiver rejects duplicate terminal messages and later events for a terminal job. A cancel command uses its own request envelope ID and names the target job_id in its payload. The cancel response acknowledges the control request. The original job still emits exactly one terminal message using its original request_id. Cancellation preserves persisted diagnostics.

## 12. Operation contract summary
| Operation | Input | Output | Notes |
|---|---|---|---|
| capabilities | protocol version | supported operations, schema versions, feature flags, build SHA | mandatory handshake |
| analyze_reference | managed asset ID/URI, SHA, media type, analysis version | StyleProfile + confidence/issues | never changes source image |
| validate_boundary | normalized regions, source refs, tolerance policy | region validity + diagnostics | original CAD remains untouched |
| generate | generation-request schema | generation-result schema | stock constraints are generation inputs |
| edit | expected revision/hash, atomic command | new geometry + changed IDs + invalidation set | stale revision rejected |
| validate_design | geometry/run ID, rule set | design gate report | includes geometric invariants |
| evaluate_piece_fit | face ID, candidate stock specs, process rules | per-stock 2D fit report | true polygon containment |
| evaluate_3d_cut | face/stock/thickness/process | 3D cut feasibility report | independent from 2D fit |
| nest_batch | face set, stock inventory, kerf/allowance policy | placements, quantities, waste/utilization, exceptions | batch-level optimization |
| validate_fabrication | piece/3D/batch results | fabrication gate report | missing data = NOT VERIFIED |
| replay | stored request and requested engine build | replayed result + reproducibility comparison | no seed cherry-picking |
| cancel | job_id and request_id | cancellation acknowledgement/error | safe checkpoint; diagnostics retained |

## 13. Geometry payload notes
- Region outer_ring and holes are ordered XY coordinate sequences in mm. Ring closure is implicit; do not duplicate the first point as a final coordinate unless an adapter specifically requires it.
- Source CAD provenance is carried by source_entities, source_spans, source_to_project_transform and per-ring source_segment_mappings (§2.2); result BoundarySegments preserve source_mapping_id and directed parameter sub-intervals.
- A generated Seam contains one canonical coordinate sequence and exactly two adjacent face IDs. Faces contain ordered boundary_uses referencing Seam IDs or external boundary segment IDs, not duplicate seam geometry.
- The result geometry envelope includes a boundary_segments array. Face boundary_uses must resolve to either a seam ID in seams or a boundary-segment ID in boundary_segments. This preserves imported outer/hole/obstacle edges without duplicating them into each face.

- The result schema is the interchange representation. Internal engine classes may differ, but conversion must preserve all IDs, references and invariants.
- V2.0 P/M/S area targets are 0.35/0.50/0.15 with accepted ranges and must sum to 1.0. The request carries grade_control_mode: style_priority (current visual-iteration default; ratios reported/advisory) or enforce_targets (apply accepted ranges during generation). The result echoes the mode and reports actual grade areas in both modes. Shape/adjacency/rhythm from the selected reference must not be distorted to force ratios in style_priority mode.
- The request payload schema fixes hard constraints such as minimum 5 genuine edges and prohibited triangles/four-way junctions. A client cannot disable them through request flags.
- The result payload records genuine_effective_edge_count per face, canonical endpoint references, exact area and grade summaries, and echoes grade_control_mode. A schema-valid payload is not a design PASS; semantic validation must reconcile it with the request boundary.

## 14. Schema files and validation status
Operation payload selector:
- schemas/operation-payloads.schema.json — request/result payloads for all supported operations (11 × 2)
- examples/operation-payloads.valid.json and operation-payloads.invalid.json — positive and negative fixtures for each operation/direction

Transport envelopes:
- schemas/engine-request-envelope.schema.json
- schemas/engine-job-accepted.schema.json
- schemas/engine-job-event.schema.json
- schemas/engine-result-envelope.schema.json
- schemas/engine-error-envelope.schema.json

Generate operation payloads:
- schemas/generation-request.schema.json
- schemas/generation-result.schema.json

Fixtures cover valid request/accepted/event/result/error envelopes; valid generation payloads; invalid minimum-edge and QA-gate payloads; and schema-valid but semantically invalid endpoint/area cases. The generation payload schemas deliberately exclude the outer protocol envelope; request_id/operation/protocol_version and terminal state are validated by the envelope schemas. All 11 non-generation operations now have explicit request and result payload definitions in schemas/operation-payloads.schema.json, selected by operation and direction. Positive and negative fixtures cover all 22 payloads in examples/operation-payloads.valid.json and operation-payloads.invalid.json. The generic transport envelope remains separate; the adapter validates both the transport envelope and the selected operation payload. Any future operation must add its request/result definitions and positive/negative fixtures before implementation.

`tools/validate_g1_schemas.py` is wired into `.github/workflows/governance.yml`. It performs Draft 2020-12 meta-schema checks, validates generate and all non-generation operation payload fixtures plus transport fixtures, checks request/result correlation, enforces approved tolerance policies for production, and semantically checks endpoint-node identity, face cycles, opposite seam traversal, one adjacency per seam, node incidence, per-face area, region coverage conservation and P/M/S summary consistency. Governance CI runs 49216644965 (pull_request) and 49216639379 (push) passed on commit 2474e7c2854978412d21dd5b81fbda48150a6ce5. This validates the interchange fixtures, not the runtime geometry engine or visual/fabrication acceptance.


## 15. G0 integration compatibility and evidence scope
- The immutable input_binding.seed is the requested seed, never the substituted effective seed. Completed generation results carry seed_execution (requested_seed, effective_seed, ordered seed_attempts with returncode/pass). The first attempt is the requested seed; retries are only permitted after failure under a fixed, versioned recovery_policy_id, stop at the first passing attempt, and do not alter source, style, thresholds or other parameters. All failed attempts and diagnostics must be preserved; failures/cancellations preserve their attempt history in error details. This is the G0 deterministic recovery pattern, not visual seed selection. Replay must reproduce the recorded effective seed and recovery policy.
- Region coverage is checked separately for overlap, uncovered area and outside area against the canonical normalized polygon, with hole exclusion. A total-area sum alone is insufficient. Native curve fidelity is separately verified against source CAD within the approved policy. Contract fixtures do not establish production tolerances or native curved-span runtime conformance.
- The owner disposition in PR #59 preserves archived curvature-adjusted samples with recorded 9-edge cases and historical 1170×570 pressure-fit exceptions. Do not distort those locked visual samples, silently round their counts, or weaken the current 5–8 classification/production result gate. Keep nonqualifying evidence in diagnostics/history, and use actual user/vendor stock specifications. Further geometry/production policy resolution is G2/G3/G5 work, not a G1 blanket exception.
- Internal shared seams must satisfy the current V2.0 §6.3.1 natural curvature rule, for all styles; imported outlines are exempt. No moving junctions or redistributing stones merely to satisfy the curvature rule. The approved five-style engine line is the G0 reference; 0.8.6-dev is archive only.
