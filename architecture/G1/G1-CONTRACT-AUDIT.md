> Current controlling record (2026-12-15): G1 architecture PASS on PR #60 integration per [formal acceptance](../../development/records/G1-FINAL-ACCEPTANCE-20261215.md). The earlier G0/PR #45/Codex/WorkBuddy pending-review statements below are historical snapshots, not active work instructions. Same-endpoint technical review performed by ChatGPT; no new independent reviewer is claimed. Runtime, final visual, fabrication, delivery and ordinary parallel product writes remain separate.

# G1 Architecture Contract Audit — 2026-12-14

## 1. Purpose and status
This is an internal technical consistency audit of the G1 architecture documents and interchange contracts. It is not a G1 gate release, runtime engine test, visual acceptance or fabrication acceptance.

- Owner: ChatGPT (G1 architecture)
- Core implementation reviewer: Codex (review pending)
- Supporting execution: WorkBuddy, only under Codex delegation
- Tracking: Issue #44, Draft PR #45
- Branch: `architecture/g1-contracts`
- Current formal G1 gate: **NOT VERIFIED**
- Last verified contract-level CI: **PASS** on parent head `22bb2f142bd9dd4ec9993a5e718bbf930187ab6e` (PR run 49221392855; push run 49221387222). CI for the evidence-refresh commit is pending.

## 2. Material inconsistencies found and corrected

### A. Development ownership contradiction
Some Issue #44 and G1 handoff wording still described WorkBuddy as the independent G3 engine owner, contrary to the owner's latest direction.

Correction:
- Codex is the primary owner of G0, G2, G3 core engine and later core integration.
- WorkBuddy is a delegated support endpoint; it cannot independently change the selected algorithm, visual shape strategy, shared-seam topology or engine contract.
- ChatGPT owns G1 architecture and contracts.
- Issue #44, API intro, review checklist and handoff files now follow the same allocation.

### B. Wire envelope versus operation payload mismatch
The API described a common transport envelope, while the original generation schemas also embedded operation/request correlation fields at the payload root. This left unclear which object a worker should serialize and validate.

Correction:
- The common request envelope now carries `protocol_version`, `request_id`, `operation` and `payload`.
- Generate request/result schemas validate only their operation payloads.
- Separate schemas cover accepted-job acknowledgement, non-terminal job events, completed result envelopes and failed/cancelled error envelopes.
- The event contract no longer duplicates terminal result/error messages.

### C. Tolerance policy provenance gap
The geometry contract required every run to record effective tolerance values, but the request/result schemas only carried a policy ID.

Correction:
- Request now requires policy ID, version, status and all named effective numeric values.
- Result must echo the exact values in its input binding.
- Production generation is schema-rejected unless the policy status is approved.
- Candidate and fixture-only profiles are allowed only in diagnostic-only mode.
- Numeric values in examples are explicitly fixture-only placeholders, not product defaults. Codex G2 must derive production values from evidence.

### D. Positive result fixture was not a coherent geometric example
The former positive result fixture had no internal seams, did not match the request boundary area, and its stored face area did not match the face boundary coordinates. Schema acceptance alone had hidden these contradictions.

Correction:
- Replaced it with a three-face topology fixture covering a 1500 × 1200 mm region.
- The fixture has two canonical shared seams, three closed faces, exact per-face polygon areas, total region area conservation and P/M/S area summaries of 35/50/15.
- All QA gates remain NOT VERIFIED; it is a contract fixture, not a visual sample or production result.

### E. Current grade-ratio waiver and reusable style-library lifecycle

The architecture previously treated V2.0 P/M/S 35/50/15 targets as always-enforced generation constraints, while the owner had paused ratio enforcement for the current visual iteration and prioritized reference-style size distribution/interlock.

Correction:
- Added grade_control_mode: style_priority (current visual-iteration default; ratios reported/advisory) and enforce_targets (V2.0 ranges enforced when explicitly reactivated).
- Request/result payloads bind and echo the selected mode.
- Validator tests that a PASS result outside target ranges is accepted in style_priority but rejected in enforce_targets. The latest verified CI runs 49221392855/49221387222 pass these mode-specific checks.
- Added a reusable user-level Style Library with immutable original assets, versioned profiles, archive/reuse and project-pinned snapshots. Existing projects/runs cannot be changed by later library edits.

### F. Semantic validator was too shallow
The previous checker did not fully prove endpoint-node existence, endpoint-coordinate agreement, opposite shared-seam traversal, unique adjacency records, per-face area consistency, region-area conservation or P/M/S summary reconciliation.

Correction:
- Added schema-valid negative fixtures for a missing seam endpoint and area mismatch.
- Validator now checks node references, endpoint coordinates, closed ordered face cycles, exactly two opposite seam uses, one adjacency record per seam, boundary-segment incidence, node seam incidence, per-face polygon area, region area conservation and grade-summary consistency.
- The negative fixtures pass JSON Schema validation but are rejected by semantic validation, demonstrating the distinction between shape validation and cross-object invariants.

## 3. Current automated evidence
Latest successful governance runs:
- `49221392855` — pull_request, PASS
- `49221387222` — push, PASS

Verified in the successful run:
- Draft 2020-12 validation: 3 payload schemas + 5 transport schemas; the operation selector covers all 11 non-generation operations × request/result.
- Positive/negative generation payload fixtures.
- Request, accepted-job, event, result and error envelope fixtures and request correlation.
- Production rejection of unapproved tolerance policy.
- Exact project/style/seed/tolerance input binding.
- Face cycles, endpoint-node references and opposite shared-seam traversal.
- One adjacency record per seam and exact node incidence.
- Per-face area, region area conservation and P/M/S summary consistency.
- Schema-valid broken-topology and area-mismatch fixtures rejected semantically.
- Current grade-control mode test: style_priority permits advisory ratios while enforce_targets rejects ratios outside accepted ranges.
- Reusable Style Library and immutable project-pinned style profile snapshots are documented; destructive deletion of in-use versions is prohibited.
- Governance verifier and recovery verifier PASS.
- 29/29 governance tests PASS.
- Attribution for the cited baseline head `22bb2f142bd9dd4ec9993a5e718bbf930187ab6e`: 26 named update logs cover 75 changed paths. The later evidence-refresh commit `5139c525e3bb550e54ca392d523b028de99fb7af` has its own passing CI and attribution recorded in PR #45.

## 4. Explicit limits — not proven by this audit
- No production geometry engine was run.
- No 120 m² layout was generated or visually inspected.
- No visual similarity claim is made for any style.
- No actual CAD/DXF round-trip or target-CAD hatch test was run.
- No 2D stock contour fit, 3D cutting or batch nesting was executed.
- Area conservation in the fixture does not prove non-overlap for arbitrary generated geometry; runtime geometry checks must independently test overlap and voids.
- All 11 non-generation operations now have request/result payload schemas and positive/negative fixtures. Codex semantic review and runtime conformance remain NOT VERIFIED; future operations must extend the registry before implementation.
- Production tolerance numeric values remain open for Codex G2 derivation.
- Codex review of the G1 contract remains pending.
- G0 baseline recovery remains NOT VERIFIED; G1 cannot be formally released before the roadmap dependency and internal review.

## 5. Next G1 actions
1. Complete the remaining domain/API consistency review, especially region/obstacle boundaries, source-boundary immutability and CAD export entity semantics.
2. Have Codex review the transport/payload separation and tolerance-policy binding before G2 prototypes treat the generate contract as frozen.
3. Record Codex feedback as explicit change requests; do not create a competing API or algorithm branch.
4. Keep G1 gate NOT VERIFIED until G0 and internal review conditions are met.


## 2026-12-15 final contract remediation (supersedes the two prior FAIL findings)

G0 is now PASS: PR #58 merged the G0 integration stack to main and the closure record reports all 11 criteria PASS. The ABCDE visual baseline remains frozen.

**C1 — native CAD source provenance: implemented in this G1 candidate.** Generation requests include source entity catalogue, source span/part catalogue aligned to G0, source-to-project affine transform and exactly one directed source mapping per normalized ring edge. Result BoundarySegments retain source mapping ID and exact parameter sub-interval. Semantic validation rejects missing/duplicate mappings, unknown entity/span references, out-of-range intervals, direction mismatch, transform mismatch and gaps/overlaps. Runtime evaluation of the original CAD curve remains an adapter-level test and is not claimed by this contract fixture.

**B1 — request/result binding: implemented in this G1 candidate.** All request envelopes use RFC 8785 JCS UTF-8 canonicalization and SHA-256 over the full envelope excluding only the digest member. The digest covers request ID, operation and complete payload and is echoed by accepted/event/result/error envelopes. The receiver recomputes it against the immutable registered request and compares project/revision/boundary/source SHA/transform/style/seed/tolerance fields.

Fresh governance CI and one targeted semantic review remain required before formal G1 PASS. Contract fixtures do not assert production runtime, visual or fabrication acceptance.


## CI evidence update — 2026-12-15
PR governance run `49508963110` on head `800cca0708919029d9480569d9e0a66582f37b3a` completed PASS. It executed the G1 schema/semantic validator, governance verifier, recovery verifier, 29 governance tests and named update-log attribution. The source-provenance and RFC 8785 request-binding contract fixtures passed. The remaining gate is WorkBuddy's focused read-only review and ChatGPT's formal acceptance; native CAD runtime evaluation remains a separate runtime obligation.


## Final disposition
See development/records/G1-FINAL-ACCEPTANCE-20261215.md. All G1 contract-level acceptance items closed; runtime native CAD curved evaluation and production engine conformance remain downstream NOT VERIFIED. Candidate 8f2042a69ea79778ce1625993577fe9bb18850ad; CI 49515298081 PASS; PR #60 integration required for release.
