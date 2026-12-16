> **G2 control update 2026-12-16:** The earlier role allocation below is superseded for G2 only. ChatGPT / Chat directly executes G2 per user instruction. G2 reuses G0 PASS and G1 PASS; no morphology re-research or ABCDE re-generation. Codex remains G3 core owner after G2 PASS. See Issue #61 and development/records/G2-CHATGPT/G2-SCOPE-RESET-AND-PLAN-20261216.md.

# G1 Architecture Contract — Natural Stone Studio
Status: G1 TECHNICAL ARCHITECTURE PASS on integration of PR #60; Engine Port v1.0 frozen. Tracking Issue #44 / PR #60.
Product authority: V2.0 Master Specification. Current main/base: 4660d185e5ed457528ab3c73864002ec75e90b8e.

## 1. Product architecture
Natural Stone Studio is a desktop-first engineering application built around a replaceable, versioned geometry engine. The application layer owns project lifecycle, CAD adapters, reference/style library, material inputs, user workflow, editing commands, QA presentation, numbering/details/statistics and drawing/export orchestration. The engine owns geometry normalization, layout/shape synthesis, canonical topology/shared seams, generation-stage constraints and machine-verifiable geometry diagnostics. Fabrication and delivery services consume the same canonical domain model and engine port.

Logical layers:
1. Presentation: desktop shell, project navigator, CAD canvas, style/material dialogs, generation workspace, QA panels, edit tools, drawing sheets and reports.
2. Application services: project controller, CAD import, reference library, material catalog, generation jobs, edit command coordinator, QA orchestrator, numbering/detail registry, statistics and export.
3. Ports/adapters: versioned engine API, CAD readers/writers, optional DWG converter, storage, report/export formats.
4. Canonical domain: project, source assets, regions, boundaries, nodes, seams, faces, adjacency, style profiles, fabrication specs, runs, edits, QA, numbering, details, nesting and exports.
5. Engine: geometry kernel, boundary model, layout, shape synthesis, seam coordination, generation-stage grade/fabrication constraints and design QA.

No UI module imports engine internals. No engine module depends on UI, Qt, CAD display, project database or drawing sheet layout.

## 2. M1–M6 module responsibility
- M1 Project/CAD: new/open/save, DXF, DWG adapter, unit/scale confirmation, closed rings, holes, obstacles, multiple independent regions, boundary preview and source preservation.
- M2 Reference/Style: exact user image import, reusable user Style Library, immutable bytes/SHA/provenance, independent A–E and custom profiles, versioned feature extraction, one main style per generation.
- M3 Material/Fabrication: multi-vendor stock library, L/W/H, usable dimensions, finished thickness, process, cut direction, kerf, allowance, max area/length/width, minimum effective width and neck constraints.
- M4 Generation: request assembly, capabilities handshake, job queue/progress/cancel, full-area layout, style-conditioned shapes, shared seams, generation-stage P/M/S and fabrication constraints.
- M5 QA/Edit: independent design/fabrication/delivery gates; stone selection; local shape/size/seam/adjacency edits; local reflow; undo/redo and dependency invalidation.
- M6 Delivery: P/M/S/W numbering; separate detail IDs; exact-outline grouping subject to fabrication signature; detailed dimensions; bill of quantities; stock nesting; DXF/CSV/XLSX/PDF exports.

## 3. Confirmed work allocation (owner instruction, 2026-12-14)

- **Codex — primary core technical lead for G3 and subsequent integration:** general core generation engine, visual-critical geometry, and core integration after G2 technical release. G2 is directly executed by ChatGPT / Chat under the owner's 2026-12-16 instruction. Codex owns final technical direction for the core generation algorithm.
- **WorkBuddy — Codex supporting implementation endpoint:** may own bounded application-layer modules (desktop shell/UI, project workflow/persistence, CAD adapters/preview, reusable Style Library UI, material/stock forms, QA/edit/report/export presentation) after G0/G1 release and G1 contract freeze. It also handles delegated test harnesses/fixtures, regression/performance, adapters, scaffolding, routine non-core implementation, documentation, packaging and evidence. WorkBuddy is not an independent G3/core-algorithm owner; core geometry, visual strategy and Engine Port changes require Codex review/acceptance.
- **ChatGPT — G1 architecture owner and G2 execution lead:** application architecture, domain model, geometry/topology, engine API, workflow/persistence, QA matrix, and direct G2 G0→G1 bridge/technical gap closure. Codex reviews the G1 contracts before they are frozen for G2/G3 implementation.
- **Owner:** visual and complete software function/use acceptance; no code review or technical debugging.

The owner reports Codex calculations have so far matched the required visual direction most closely. This owner-directed endpoint allocation supersedes only the older endpoint assignment in V2.0 §15.3; V2.0 product requirements and hard quality constraints remain authoritative. Because Codex quota is scarce, reserve it for visual-critical computation, core implementation and decisive technical review. WorkBuddy/scripts handle repetitive, low-risk and mechanically verifiable tasks. Do not purchase upgrades/services without approval. One Issue/branch has one writing owner; WorkBuddy support uses separate Issues/branches and non-overlapping paths.

Application-layer implementation may be delegated to WorkBuddy after G0/G1 release against the frozen Engine Port, potentially in parallel with Codex's G2/G3 work when dependencies are isolated. Full integration, stability and release remain G6. G1 documents may be designed while G0 runs, but G1 cannot be recorded PASS until G0 dependency and internal technical review are satisfied. G2/G3 implementation cannot bypass the roadmap gates.

## 4. Geometry and data invariants
- Internal coordinates are millimetres in an explicit project-local XY frame. Source CAD bytes, entity handles/layers and source-to-project transform are retained.
- Topological identity is explicit ID/reference based, never inferred solely from floating point equality.
- One physical shared seam is one canonical Seam entity and one geometry. Both adjacent faces reference the same seam ID in opposite traversal directions.
- A face boundary is a closed ordered cycle of shared seams and source-boundary segments. Do not duplicate shared seam coordinates inside each face as independent geometry.
- Each stone records at least five genuine effective edges under the run-bound semantic-edge policy; no artificial vertices to inflate edge count.
- Default joint width is 0 mm. Non-zero only when explicitly set.
- V2.0 P/M/S targets 35/50/15 and accepted ranges remain available. Current visual iteration defaults to style_priority (ratios reported/advisory); enforce_targets applies ratios only when explicitly reactivated. Preserve the selected reference's size distribution, adjacency/interlock and spatial rhythm; do not distort shapes to force quotas.
- Stock/process constraints must enter the generation request. Single-stone 2D fit, thickness/3D feasibility and whole-batch nesting are separate checks.
- Every generation request binds a named tolerance policy with all effective numeric values; results echo them. Production requires an approved policy; fixture/candidate policies are diagnostic-only.
- Original reference images are immutable. Each run binds one selected original image SHA and one profile version. Reusable library entries can be archived, but project/run-pinned profile versions remain resolvable.
- Design, fabrication and construction-delivery QA are independent PASS/FAIL/NOT VERIFIED gates.

## 5. Application workflow and persistence
Detailed user workflow is in APPLICATION-WORKFLOW.md; project package, revision, undo/redo, autosave and invalidation are in PROJECT-PACKAGE.md. Geometry/topology and precision rules are in GEOMETRY-CONTRACT.md. User-facing functions and developer tests are in QA-AND-USER-ACCEPTANCE.md.

## 6. Engine contract
ENGINE-API.md and schemas define the versioned engine boundary. Codex-led G2 prototypes and Codex-led G3 implementation must use the same contract; WorkBuddy consumes it for the bounded application track and Codex-delegated support tasks. Any breaking change requires a versioned proposal, migration/compatibility note and regression evidence; no parallel API forks.

## 7. Open decisions — must not be guessed
- Canonical effective-edge counting, curve treatment, angle tolerance and merge window.
- P/M/S overlapping size-band classification and W interaction with P/M/S area denominator.
- Numeric acute-angle, neck-width, aspect-ratio, curvature and seam-continuity thresholds not fixed by V2.0.
- Vendor-specific stock dimensions, process, kerf, allowance and cutting orientation.
- DWG converter choice/licensing/deployment.
- DXF seam polyline representation and closure-bit semantics where earlier drawing instructions and shared-seam topology need reconciliation.
- Visual goal discrepancy: recent owner direction is 80–90%; V2.0 currently states 70–80%. Preserve the higher owner target in test planning, but controlled V2.0 revision is required before treating it as the formal numeric spec.

## 8. G1 completion definition
G1 documentation is complete when V2.0 M1–M6 and §§8–14 are fully traced to modules/data/API/workflow/tests; domain and topology contracts are internally consistent; request/result schemas and examples are machine-valid; persistence, failure/recovery and invalidation are explicit; G2 and G3 can implement against one engine port; and risks are recorded. Gate status remains NOT VERIFIED until G0 and internal review pass. No source code or 0.8.6 recovery archive is modified by G1.

## 9. G1 document index
- [DEVELOPMENT-ROLE-ALLOCATION.md](DEVELOPMENT-ROLE-ALLOCATION.md) — Codex primary / WorkBuddy support / ChatGPT G1 role and quota policy.
- [G3-CODEX-LEAD-HANDOFF.md](G3-CODEX-LEAD-HANDOFF.md) — Codex primary-owner G3 implementation handoff.
- [APPLICATION-WORKFLOW.md](APPLICATION-WORKFLOW.md) — complete user workflow and visible states.
- [MODULE-DEPENDENCY-MAP.md](MODULE-DEPENDENCY-MAP.md) — module dependencies, data flow and forbidden dependency patterns.
- [G1-REVIEW-CHECKLIST.md](G1-REVIEW-CHECKLIST.md) — formal gate checklist and current evidence status.
- [G1-CONTRACT-AUDIT.md](G1-CONTRACT-AUDIT.md) — inconsistencies found, corrections, CI evidence and explicit remaining limits.
- [DOMAIN-MODEL.md](DOMAIN-MODEL.md) — canonical entities and data invariants.
- [GEOMETRY-CONTRACT.md](GEOMETRY-CONTRACT.md) — coordinates, precision, topology and DXF rules.
- [ENGINE-API.md](ENGINE-API.md) — engine port, operations, jobs, errors and compatibility.
- [PROJECT-PACKAGE.md](PROJECT-PACKAGE.md) — project format, revisions, undo/redo, autosave and invalidation.
- [QA-AND-USER-ACCEPTANCE.md](QA-AND-USER-ACCEPTANCE.md) — full technical test matrix and owner use acceptance.
- [TRACEABILITY.md](TRACEABILITY.md) — detailed V2.0 traceability.
- [DECISION-REGISTER.md](DECISION-REGISTER.md) — fixed decisions, unresolved issues and risks.
- [G3-WORKBUDDY-HANDOFF.md](G3-WORKBUDDY-HANDOFF.md) — WorkBuddy supporting-execution assignment under Codex.
- [schemas/](schemas/) — machine-readable generation request/result contracts.
- [examples/](examples/) — positive and negative API request/result fixtures.

WORKBUDDY-APP-HANDOFF.md is the active bounded application-layer handoff, Issue #62. Codex retains core G2/G3 and integration authority.


## Historical 2026-12-15 intermediate stage update
G0 is complete and merged to main by PR #58; the G0 closure record reports all 11 completion criteria PASS. The ABCDE visual baseline remains frozen. The final G1 amendment is based on current main SHA `4660d185e5ed457528ab3c73864002ec75e90b8e` and adds complete native CAD source-span provenance plus RFC 8785 request-digest/receiver-binding rules. PR CI run 49508963110 on head 800cca0708919029d9480569d9e0a66582f37b3a is PASS. G1 remains NOT VERIFIED pending WorkBuddy's focused read-only semantic review and formal gate acceptance. Runtime CAD evaluation and production engine conformance remain downstream checks.


> Current controlling record (2026-12-15): G1 architecture PASS on PR #60 integration per [formal acceptance](../../development/records/G1-FINAL-ACCEPTANCE-20261215.md). The earlier G0/PR #45/Codex/WorkBuddy pending-review statements below are historical snapshots, not active work instructions. Same-endpoint technical review performed by ChatGPT; no new independent reviewer is claimed. Runtime, final visual, fabrication, delivery and ordinary parallel product writes remain separate.
