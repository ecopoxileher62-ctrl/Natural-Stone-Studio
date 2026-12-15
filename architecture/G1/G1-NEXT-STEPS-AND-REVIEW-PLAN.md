# G1 Next Steps and Cross-Endpoint Review Plan

Date: 2026-12-14 (Asia/Shanghai)  
Tracking: Issue #44 / Draft PR #45  
Branch: `architecture/g1-contracts`  
Latest reviewed parent head before evidence-refresh commit: `22bb2f142bd9dd4ec9993a5e718bbf930187ab6e`

## 1. Current verified position

### G0 — PASS / integrated
- G0 integration PR #58 is merged to main; the G0 closure record reports 11/11 completion criteria PASS.
- G0 execution is complete; do not reopen old AB recovery or repeat completed G0 work. The latest boundary-prototype checkpoint is PR #48, branch `codex/g0-boundary-01a272d5`, SHA `4207f23921efd160cff789e1be4d800628ca4877`.
- The 12 archived boundary groups have global reconstruction subchecks passing, but independent cases 44/45 still have width/aspect-ratio risks and the hole cases retain four-edge pieces. This is not an accepted general generator or a G0 pass.
- Codex has opened the five-style junction work package. Preserve A-field 1.0 and exact A/B/C/D/E originals; do not substitute or silently blend references.
- WorkBuddy Issue #47 is a read-only support assignment for independent boundary/CAD/geometry verification. It cannot change Codex's core algorithm or thresholds.

### G1 — architecture and schema package prepared, formal gate NOT VERIFIED
- Draft PR #45 remains OPEN/DRAFT; this branch is architecture/schema/governance only.
- Last verified CI on parent head `22bb2f142bd9dd4ec9993a5e718bbf930187ab6e`: PR run 49221392855 PASS and push run 49221387222 PASS. CI for this evidence-refresh commit is pending.
- That run validated 3 payload + 5 transport schemas; all 11 non-generation operations × request/result with 22 positive and 22 negative fixtures; generation/envelope fixtures; tolerance approval; style_priority/enforce_targets semantics; topology/area semantics; governance/recovery verification; and 29/29 governance tests.
- The earlier per-commit attribution failure is resolved: the plan/role batch was committed atomically with its named log, and both current push and PR CI now pass.
- No generator/runtime source, production DXF, original reference image or 0.8.6 recovery archive is changed by G1.

## 2. Confirmed responsibility model
- **Codex — primary development endpoint and overall core technical lead:** G0 source/baseline, G2 mathematical models and feasibility prototypes, G3 core generator and visual-critical geometry, core algorithm decisions and integration.
- **ChatGPT — G1 architecture owner:** application/engine boundary, domain model, geometry/topology contracts, Engine Port, workflow/persistence, QA and traceability.
- **WorkBuddy — Codex's supporting implementation endpoint:** bounded test/fixture/regression/adapters/scaffolding/documentation/packaging tasks; after G0/G1 release and Engine Port freeze, it may own separate application-layer modules (desktop UI, project workflow/persistence, CAD preview/adapters, Style Library UI, material/stock forms, QA/edit/report/export presentation). It does not own the G3 core algorithm or change visual-critical geometry/API without Codex acceptance.
- **Owner:** visual output and complete user-facing function/operation/construction-use acceptance only; no code review or debugging.
- Codex quota is reserved for visual-critical reasoning, core calculation/implementation and decisive review. No paid upgrade or external compute without explicit approval.

## 3. Immediate G1 completion sequence

| Step | Owner | Action | Exit evidence |
|---|---|---|---|
| G1-A | ChatGPT | Keep this branch docs/schema-only; complete one consistency audit across API, payload selectors, envelope correlation, domain model, workflow, project revisions, CAD serialization and QA matrix. | No unresolved internal contradiction; exact commit and audit note. |
| G1-B | CI / ChatGPT | Commit each update atomically with a new named update log; refresh PR evidence from current CI, not stale run IDs. | Push and PR governance CI both PASS on the same head. |
| G1-C | Codex | At a stable G0 checkpoint, review the G1 package once as a consolidated packet. Focus on Engine Port boundary; envelope/payload split; boundary_segments and face-cycle/shared-seam identity; tolerance provenance; style binding and style_priority; fabrication stock inputs; operation payload semantics; DXF shared-seam serialization. | ACCEPT / CHANGE REQUIRED / OPEN per item, with concise evidence. No parallel API fork. |
| G1-D | ChatGPT | Apply only accepted, bounded contract corrections; update schemas, fixtures, traceability and decisions; rerun CI. | Codex review resolved or explicitly carried as non-blocking. |
| G1-E | Internal technical reviewer | Once G0 is PASS and G1 review/consistency conditions are met, append formal G1 acceptance. | G1 PASS with candidate SHA, reviewed scope, CI, residual risks and explicit G2 release. |

**G1 document completeness and JSON Schema CI do not equal G1 PASS.** G0 is a hard dependency. This plan does not authorize G2/G3 core implementation before the gates.

## 4. Codex review questions — one consolidated request
1. Is the Engine Port request/result/envelope split suitable for the runtime architecture?
2. Can every face boundary be reconstructed losslessly from canonical seam IDs plus immutable boundary-segment IDs, including holes/obstacles?
3. Are endpoint-node identity, opposite seam traversal, adjacency cardinality and face-cycle semantics sufficient for deterministic topology?
4. Are tolerance-policy ID/version/status/effective values bound to each run/result, with candidate policies blocked from production?
5. Does style_priority preserve current visual-first requirements while retaining optional enforce_targets?
6. Are stock/process constraints represented early enough in generation without inventing vendor defaults?
7. Do all 11 non-generation payload schemas agree with the common transport envelope?
8. Is one shared-seam PL/LWPOLYLINE per physical seam implementable in target CAD, with open seam entities and closed composite face loops?

Codex should not spend quota rewriting documents or repeating inventory. Concise field-level technical review is enough.

## 5. Open decisions — do not guess
- Production tolerance values: derive in G2; fixture values are not product defaults.
- Genuine effective-edge counting, curve treatment, angle tolerance and merge window: G2 evidence + Codex decision; legacy 0.15°/140 mm is candidate only.
- Acute-angle, aspect-ratio, neck-width, curvature and long-seam thresholds: derive/test against approved references and fabrication constraints.
- P/M/S overlapping size-band classification and W class/area denominator/numbering interaction: preserve separate area_grade and number_class until evidenced.
- Visual similarity target: latest owner direction 80–90% supersedes older 70–80% working target; update master spec through controlled revision. Never equate a machine score with human visual PASS.
- DXF closure-bit and target-CAD round-trip: confirm with a minimal fixture; individual shared seams may be open PLs while complete face loops must close/hatch.
- DWG converter/licensing and vendor stock data: no paid product selection or invented manufacturer values.

## 6. After G1 release
1. **G2 — Codex lead:** mathematical models, candidate-route comparison, controlled prototypes, failures/coordinates, sensitivity and complexity. WorkBuddy provides bounded runners, fixtures and batch evidence.
2. **G3 — Codex lead:** implement selected general engine, shared geometry/topology and fabrication-aware generation. WorkBuddy supports non-overlapping tests/adapters/engineering tasks.
3. **Application track — WorkBuddy under Codex:** after G0/G1 release, build bounded UI/application modules against frozen G1 contracts, using mocks until the real engine is ready. Parallel work is allowed only where dependencies are isolated; it does not bypass G2/G3/G4/G5.
4. **G4:** each original style independently evaluated on formal 120 m² and multiple boundary classes; owner judges visual acceptance from genuine software output.
5. **G5:** fabrication, edits, numbering, detail drawings, statistics, DXF/CAD round-trip and construction-delivery acceptance.
6. **G6:** complete integration, persistence/recovery, Windows install/stability/performance, cross-endpoint sync and final user workflow/construction-use acceptance.

## 7. Owner-facing acceptance
The owner is not asked to inspect code, schemas, logs or algorithm reports. Development endpoints resolve technical issues and present only real visual output using approved original images, working software functions/operation sequence, and practical design/processing/construction usability. Until those are ready, record PASS / FAIL / NOT VERIFIED honestly.


## 2026-12-15 current G1 finalization checkpoint
The owner has confirmed G0 completion. The two Codex review FAIL findings are remediated in the current-main-based G1 candidate: native CAD source mapping and RFC 8785 request/result binding. Fresh PR CI is PASS (run 49508963110 on head 800cca0708919029d9480569d9e0a66582f37b3a). Remaining G1 work is one WorkBuddy read-only targeted semantic review, final consistency and formal acceptance. Runtime CAD curve evaluation and production engine conformance remain downstream tests.
