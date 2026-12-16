> **Scope override 2026-12-16:** G2 is directly owned/executed by ChatGPT / Chat. The G2 ownership section below is historical only and must not be executed. No G2 work is delegated to Codex or WorkBuddy. Codex remains the G3 core owner after G2 PASS. See Issue #61 and development/records/G2-CHATGPT/G2-SCOPE-RESET-AND-PLAN-20261216.md.

# Codex Primary-Owner Handoff — G3 (G2 superseded)

## 1. Role
Codex is the primary core technical endpoint for G3 and subsequent integration after G2 PASS. G0 is complete; G2 is owned by ChatGPT / Chat under the owner's 2026-12-16 instruction. The owner has reported that Codex's calculation results have so far aligned most closely with the required natural-stone visual style. Therefore visual-critical calculations and core algorithm work must remain Codex-led.

## 2. Required starting inputs
- Latest main SHA and active G0 Issue/PR evidence; no source baseline is assumed approved until G0 records PASS.
- Full V2.0 and current DECISIONS.md.
- Current original A/B/C/D/E image register and original SHA-256 assets. Use only owner-supplied originals or explicitly approved references.
- G1 contract files: README, DOMAIN-MODEL, GEOMETRY-CONTRACT, ENGINE-API, all transport/payload schemas and fixtures, PROJECT-PACKAGE, QA-AND-USER-ACCEPTANCE, TRACEABILITY, validator and decision register.
- This role allocation and WorkBuddy support handoff.
- Existing G2/G3 task Issues, current branch owners and latest WorkBuddy support evidence.

## 3. Historical G2 ownership (superseded 2026-12-16; do not execute)
The following original allocation is retained only for audit history. Current G2 scope is controlled by Issue #61 and the G2-CHATGPT scope reset record; no Codex/WorkBuddy execution is authorized for G2.

Historical Codex task list:
1. Mathematical models for continuous partition/layout, organic shape synthesis, complementary convex/concave adjacency, canonical shared seams, boundary finishing and generation-stage fabrication/grade constraints.
2. Candidate-route comparison with explicit visual expressiveness, topology guarantees, boundary robustness, fabrication compatibility, complexity and failure modes.
3. Minimum feasibility prototypes and negative fixtures.
4. Route selection based on reproducible evidence, not preference or isolated best seed.
5. Derive, sensitivity-test and approve the named precision/tolerance policy values; production requests may use only an approved policy. Fixture-only/candidate policies remain diagnostic-only.
6. G2 technical review and written release evidence.

Historical note: WorkBuddy support described below does not apply to G2. No G2 task may be delegated. ChatGPT directly executes G2 under the current user instruction.

## 4. G3 ownership
After G0/G1/G2 dependencies are released, Codex leads:
- Core geometry/layout engine.
- Natural-stone shape synthesis and style-conditioned contours.
- Shared-seam coordinator and topology.
- Generation-stage grade/fabrication feedback.
- Boundary reorganization and quality validator.
- Deterministic replay, metrics, failure diagnostics and final engine integration.

WorkBuddy can implement delegated non-core components or prepare tests/adapters under separate Issues/branches. Codex must review all changes affecting generated contours, adjacency, junctions, seam topology, visual metrics or algorithm route.

## 5. Visual-critical requirements
- Use one owner-approved original reference image or its exact pinned Style Library profile per run; do not mix styles or substitute generated/network images.
- Learn and preserve the selected reference's size distribution, adjacency/interlock, seam direction, spatial rhythm and boundary style. Do not force grade quotas at the expense of the selected style.
- Match the selected image's overall stone contour character, convex/concave interlock, adjacency, seam direction/line type, scale distribution and spatial rhythm. Target visual similarity is owner-judged; do not claim machine-score equivalence.
- Avoid pebble/bubble forms, mechanical honeycomb/Voronoi, regular grids, excessive short segments, random zigzags, long continuous seams, crosses/four-way junctions, triangles, regular quadrilaterals, wedges and slivers.
- Each stone has at least five genuine effective edges; no artificial vertices.
- Default joint 0 mm; one canonical shared seam object.
- P/M/S capability remains available: current visual-first mode is style_priority (area ratios reported, not enforced); enforce_targets applies V2.0 35/50/15 and accepted ranges only when explicitly selected/reactivated. Never distort natural stone contours or create artificial size clusters to force ratios.
- Every face records genuine_effective_edge_count (minimum 5; no fake vertices); the count uses the versioned semantic-edge policy.
- Every run binds the exact tolerance policy ID/version/status and all effective values; no undocumented defaults.
- Formal evaluation area 120 m², across multiple boundary classes and multiple deterministic seeds. Retain failures and failure coordinates.

## 6. Quota-aware execution
Codex quota is limited. Use it on the high-value visual/algorithm tasks above. Do not use Codex for repeated repository inventory, routine documentation, formatting, fixture boilerplate, repeated test runs or packaging if WorkBuddy/scripts can perform those reliably. Assign WorkBuddy bounded support batches, then review concise evidence and only escalate genuinely ambiguous core decisions to Codex. Avoid repeated full-context prompts; hand off using exact commit SHA, task ID, fixture paths and known findings.

## 7. WorkBuddy delegation contract
For G3/application support after G2 PASS only (never G2), every WorkBuddy task must state:
- Codex task/parent Issue and delegated support Issue.
- Base SHA, branch, one writing owner and exact allowed paths.
- Fixed algorithm/API assumptions that WorkBuddy must not alter.
- Exact deliverables, test commands, output files and SHA-256.
- Time/iteration limits and stop conditions.
- Which results require Codex review before merge.

## 8. Required G2/G3 evidence
Include environment and dependencies, input and reference hashes, exact commands, seeds, full metrics, positive/negative cases, failures/coordinates, performance, deterministic replay and comparison with prior trusted baseline. Verify request/result envelope correlation, schema conformance, endpoint-node agreement, per-face area, region area conservation, opposite shared-seam traversal and exact tolerance-policy echo. Never hide failed seeds or choose a visually attractive output while omitting failures.

## 9. Gate discipline
G0, G1 and G2 dependencies remain mandatory. G3 must not begin before all are released. G3 technical PASS does not imply G4 visual acceptance. The owner must still review the real software output against the original image at 120 m², then later perform complete user-facing function/use acceptance. No stage is passed by a handoff document alone.
