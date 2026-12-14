# G1 Engine Port API — Draft v1.0

## 1. Purpose and boundary
This API is the only supported boundary between the desktop application and the geometry engine. Codex G2 experiments and WorkBuddy G3 implementation share it. The application owns user interaction, project persistence, CAD presentation, command history, numbering registry, detail-sheet layout, statistics presentation and export orchestration. The engine owns canonical geometry/topology, style-conditioned synthesis, generation-stage constraints and machine diagnostics. It must not import UI, CAD canvas, project database or sheet-layout code.

Default runtime is a local worker process, not a network service. Use versioned JSON messages over a replaceable adapter; newline-delimited JSON over standard input/output is the initial transport proposal. Standard output is protocol-only; diagnostic logs go to standard error. An in-process adapter may be used for unit tests but must implement the same contract.

## 2. Common request envelope
Every request includes protocol_version, request_id, operation and payload. request_id is unique. Long operations return job_id and emit progress events. The application may cancel a job; cancellation must stop at a safe checkpoint and preserve diagnostic state.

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

## 3. analyze_reference
Input: immutable project asset ID, managed asset URI, exact source SHA-256, media type, optional analysis ROI only when explicitly supplied, and analysis/profile schema version.
Output: versioned StyleProfile containing contour/shape descriptors, area/size distribution, edge-count distribution, orientation distribution, seam curvature/line-type descriptors, adjacency/packing descriptors, density/rhythm and boundary-style descriptors. Must echo source SHA. It may return low-confidence/unsupported regions; it must not fabricate missing source pixels or substitute external images.

## 4. validate_boundary
Input: normalized regions in mm/project-local XY, outer rings, hole rings, source entity references, import transform and tolerance-policy ID.
Output: per-region validity, closure/self-intersection/duplicate/overlap/orientation diagnostics, hole containment, tiny-space warnings and source mapping. A severe invalid boundary blocks production generation; no silent source mutation. Normalization is a derivative and the original CAD remains immutable.

## 5. generate
Input: project/revision, boundary revision, one style profile and source image SHA, explicit fabrication specification(s), generation parameters, hard constraints, seed and tolerance policy. Stock constraints must be part of the generation request and influence layout/synthesis. A geometry-only diagnostic mode may exist for internal experiments, but its result is clearly non-production and fabrication remains NOT VERIFIED.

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
Each run echoes request hash, engine version/build SHA, dependency versions, style-profile version and source SHA, random seed, precision/tolerance policy and project revision.
A failed or cancelled job cannot be marked completed/accepted. Partial geometry may be retained for diagnosis only, with an explicit non-deliverable flag.
Stale job output is stored as history but cannot become current project geometry if its source revision changed while the job was running.

## 9. Progress protocol
Events: job.accepted, job.started, job.progress, job.warning, job.failed_item, job.completed, job.cancelled.
Every progress event includes job_id, request_id, timestamp, stage, fraction (0..1 where meaningful), message and optional entity IDs. Events are informational; only a final result is authoritative. The application must not infer PASS from 100% progress.

## 10. Compatibility and security
Capabilities negotiation precedes generation. Required unsupported capabilities fail before work begins. API major versions change only for breaking changes; additive optional fields are minor-compatible. Unknown required enums are rejected; unknown optional metadata is preserved. File URIs are restricted to managed project assets; no arbitrary shell command or network fetch may be requested by engine payload. Every request/result is persisted with its hash for replay/audit.
