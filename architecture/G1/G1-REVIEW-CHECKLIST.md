> Current controlling record (2026-12-15): G1 architecture PASS on PR #60 integration per [formal acceptance](../../development/records/G1-FINAL-ACCEPTANCE-20261215.md). The earlier G0/PR #45/Codex/WorkBuddy pending-review statements below are historical snapshots, not active work instructions. Same-endpoint technical review performed by ChatGPT; no new independent reviewer is claimed. Runtime, final visual, fabrication, delivery and ordinary parallel product writes remain separate.

# G1 Review Checklist and Evidence Status

This checklist distinguishes document completeness from formal gate release. G1 architecture can be prepared in parallel with Codex G0, but the roadmap does not permit G1 PASS before G0 dependency and internal technical review.

| G1 acceptance item | Evidence | Status |
|---|---|---|
| M1-M6 module map and responsibility boundaries | README, MODULE-DEPENDENCY-MAP, TRACEABILITY | PASS — documented |
| V2.0 §§8-14 function traceability | TRACEABILITY, QA-AND-USER-ACCEPTANCE | PASS — documented |
| Canonical project/domain model | DOMAIN-MODEL | PASS — documented |
| Coordinate/unit/source preservation contract | GEOMETRY-CONTRACT | PASS — documented |
| Unique shared seam and closed face topology | DOMAIN-MODEL, GEOMETRY-CONTRACT, result schema | PASS — documented |
| DXF clean-line entity/lineweight/hatch contract | GEOMETRY-CONTRACT, QA-AND-USER-ACCEPTANCE | PASS — contract documented; target-CAD round-trip NOT VERIFIED |
| Versioned transport envelope and generate payload contract, including explicit boundary_segments and tolerance binding | ENGINE-API and transport/payload schemas | PASS — draft contract documented |
| Full Draft 2020-12 payload/envelope schema validation | tools/validate_g1_schemas.py; CI 49221392855 | PASS — 3 payload + 5 transport schemas |
| Transport accepted/event/result/error envelope semantics | five engine envelope schemas + positive fixtures; CI 49221392855 | PASS — correlation and terminal envelope checks |
| Semantic result validation: endpoint nodes, opposite seam traversal, area/region conservation, grade summary | validator + positive/negative topology/area fixtures; CI 49221392855 | PASS — fixture-level semantics |
| Production tolerance-policy approval gate and exact result echo | request/result schemas + validator; CI 49221392855 | PASS — diagnostic fixture/candidate cannot be production |
| Non-generation operation-specific request/result payload schemas (11 operations) | operation-payloads.schema.json; 22 positive/22 negative fixtures; CI 49221392855 | PASS — all 11 operations × request/result |
| Reusable Style Library and project-pinned immutable profile snapshots | DOMAIN-MODEL, APPLICATION-WORKFLOW, PROJECT-PACKAGE | PASS — documented |
| Visual-first style_priority and optional enforce_targets grade modes | request/result schemas, ENGINE-API, decision register, validator; CI 49221392855 | PASS — style_priority advisory and enforce_targets ratio gate verified |
| Application workflow and visible state model | APPLICATION-WORKFLOW | PASS — documented |
| Project package, revisions, undo/redo, autosave, recovery and invalidation | PROJECT-PACKAGE | PASS — documented |
| Three independent QA gates and user-facing full function trial | QA-AND-USER-ACCEPTANCE | PASS — documented |
| Codex primary-owner G3 handoff | G3-CODEX-LEAD-HANDOFF | PASS — documented |
| WorkBuddy support handoff and non-overlapping delegation rules | G3-WORKBUDDY-HANDOFF | PASS — documented |
| Owner-directed role hierarchy and Codex quota protection | DEVELOPMENT-ROLE-ALLOCATION, repository handoff/governance docs | PASS — documented |
| WorkBuddy application-layer implementation role | WORKBUDDY-APP-HANDOFF, DEVELOPMENT-ROLE-ALLOCATION | PASS — future scope documented; implementation HOLD until G0/G1 release |
| G2 prototypes consume same API | Codex G2 work has not yet been integrated against this branch | NOT VERIFIED |
| Runtime integration against actual engine | No engine runtime available on this documentation branch | NOT VERIFIED |
| G0 baseline/dependency gate | Codex G0 remains open / NOT VERIFIED | NOT VERIFIED |
| Internal technical review and formal G1 release | Pending G0 and complete review | NOT VERIFIED |

## Governance evidence
- PR #45 contains architecture documentation and schemas only.
- Last verified governance CI on parent head `22bb2f142bd9dd4ec9993a5e718bbf930187ab6e`: PR run 49221392855 PASS; push run 49221387222 PASS. CI for the evidence-refresh commit is pending.
- Verified 3 payload + 5 transport schemas; all 11 non-generation operations × request/result and 22 positive/22 negative fixtures; tolerance and grade-mode semantics; topology/area checks; governance/recovery verification; 29/29 governance tests.
- Attribution: PR check 26 named update logs / 75 changed paths; push check 1 named update log / 4 changed paths.
- No product source or 0.8.6 recovery archive changed.

## Remaining blockers before formal G1 PASS
1. Codex G0 must establish and internally review the recoverable source baseline.
2. Review any G2 interface feedback and freeze the v1.0 engine contract; runtime engine integration remains a separate NOT VERIFIED item.
3. Codex must review the transport/payload split, tolerance-policy binding and semantic validation contract before the generate payload is frozen for G2/G3.
4. Codex reviews all 11 non-generation operation payload contracts for semantic compatibility; runtime implementation must conform to the validated schemas. Any future operation must extend the registry before implementation.
5. Resolve or explicitly carry forward the listed open decisions without inventing product requirements.
6. Complete internal technical review and record G1 PASS in the acceptance log only when all dependencies are satisfied.

G1 document set is prepared for review; the formal G1 gate is NOT VERIFIED. Contract-level CI is PASS, but this does not replace Codex interface review, G0 dependency release or runtime engine integration. Codex-led G3 core implementation must not start until G0, G1 and G2 are released; WorkBuddy support begins only under Codex delegation.


## 2026-12-15 amendment status
| Item | Candidate evidence | Status |
|---|---|---|
| G0 dependency | PR #58 merged; closure record 11/11 PASS | PASS |
| CAD source provenance | source entities/spans, affine transform, per-ring directed mappings, result sub-interval references | PASS — contract/fixture level |
| Request/result digest | RFC 8785 JCS SHA-256; request/ack/event/result/error echo | PASS — contract/fixture level |
| Receiver project/revision/style/boundary/tolerance comparison | semantic validator and mismatch cases | PASS — contract/fixture level |
| Candidate CI | PR run 49508963110 on head 800cca0708919029d9480569d9e0a66582f37b3a: validator, governance/recovery, 29 tests, attribution PASS | PASS |
| Targeted semantic review | only the two amended contracts | NOT VERIFIED |
| Formal G1 gate | depends on CI and focused review | NOT VERIFIED |

Schema PASS does not claim runtime CAD native-curve evaluation or production engine conformance.


## Final disposition
See development/records/G1-FINAL-ACCEPTANCE-20261215.md. All G1 contract-level acceptance items closed; runtime native CAD curved evaluation and production engine conformance remain downstream NOT VERIFIED. Candidate 8f2042a69ea79778ce1625993577fe9bb18850ad; CI 49515298081 PASS; PR #60 integration required for release.
