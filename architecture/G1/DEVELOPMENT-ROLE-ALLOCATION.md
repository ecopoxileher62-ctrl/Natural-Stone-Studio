> Current release: G0/G1 complete on PR #60 integration. See development/records/G1-FINAL-ACCEPTANCE-20261215.md. Codex leads G2 #61 and G3 core; WorkBuddy owns bounded app track #62 and supports Codex. G1 same-endpoint review is complete, not pending a repeated independent review. Ordinary concurrent product writes remain disallowed until governance prerequisites pass.

# Development Role Allocation and Codex Quota Policy

Owner instruction recorded: 2026-12-14.

## 1. Primary development ownership

**Codex is the primary development endpoint and core technical lead** for Natural Stone Studio. Codex leads:
- G0 is complete; no further G0 execution is assigned.
- G2 mathematical models, algorithm route evaluation and minimum feasibility prototypes.
- G3 general core generation engine and visual-critical geometry.
- Subsequent core algorithm integration and technical decisions.

The owner reports that Codex's calculation results have so far matched the required visual expectations most closely. This user-reported experience is the reason to place visual-critical computation and core algorithm ownership with Codex. It is not a claim that any current build or generated result has passed formal visual acceptance.

## 2. Codex quota protection

Codex quota is limited and must be reserved for work where its reasoning/calculation advantage materially affects product quality:
1. Mathematical model and core algorithm selection.
2. Natural-stone shape synthesis, contour/adjacency generation and visual-critical geometry.
3. Critical shared-seam/topology decisions that can change generated visual output.
4. Core generation engine implementation and high-risk fixes.
5. Final review/acceptance of changes that materially affect generated output.

Do not spend Codex quota on repetitive documentation, mechanical repository scans, bulk formatting, repeated fixture creation, routine test execution, packaging or evidence collation when WorkBuddy or deterministic scripts can do those tasks. Batch Codex work into coherent assignments with explicit inputs, expected outputs, tests and stop conditions. Avoid duplicate research and unnecessary parallel-agent runs. No paid upgrades, subscriptions or external compute may be started without owner approval.

## 3. WorkBuddy supporting role

WorkBuddy is Codex's supporting implementation endpoint. In addition to bounded test/engineering support, WorkBuddy may own separate, non-core application-layer modules after G0 and G1 are released and the G1 Engine Port contract is frozen. This preserves the owner's original intent for WorkBuddy to build the software application while Codex leads the core algorithm and remains the overall technical lead. WorkBuddy may implement against the public Engine Port and mocked adapters where the runtime engine is not yet available; it must not invent engine behavior or change the contract.

Suitable delegated tasks include:
- Test harnesses, fixtures, property-based test scaffolding and test data preparation.
- Running regression, performance and compatibility suites; collecting full outputs.
- CAD/file adapters, serializers and other bounded components whose behavior is already specified.
- Desktop shell and UI modules, project workflow/persistence UI, CAD import/export adapters and preview, reusable Style Library UI, material/stock forms, generation progress/cancel, QA panels, editing commands, numbering/details/statistics/report/export presentation — only after G0/G1 release and against the frozen G1 contracts.
- Non-core application/engine scaffolding, packaging and developer tooling.
- Routine non-core implementation where Codex has fixed the algorithm and API.
- Documentation, issue/PR preparation, logs, evidence bundles and handoff snapshots.

WorkBuddy may be the writing owner of a bounded app-layer task on its own Issue/branch, but remains a supporting endpoint within Codex's overall technical direction. It may not independently replace the selected route, alter visual shape synthesis, tune core geometry to chase metrics, change shared-seam topology or freeze a competing API. Codex must explicitly accept core-impacting proposals and patches before integration. Final app integration/release remains G6.

If Codex quota is temporarily unavailable, WorkBuddy may continue only already-scoped low-risk support work. It must preserve the approved algorithm and hard constraints; it cannot treat Codex unavailability as authority to choose a new route.

## 4. ChatGPT G1 architecture role

ChatGPT owns the current G1 architecture/documentation task:
- Application and engine separation.
- Canonical domain model and geometry/topology contracts.
- Versioned engine request/result/event API.
- CAD/style/fabrication/project data flow.
- Project persistence, workflow and invalidation.
- QA matrix, traceability and G3 handoff documents.

Codex reviews the G1 contract for compatibility with the selected G2 model before the interface is treated as frozen for G2/G3 implementation. ChatGPT does not create a competing production generation algorithm.

## 5. Single-writer and handoff rules

- One Issue/branch has one named writing owner.
- Codex's core algorithm branch/files are not concurrently edited by WorkBuddy.
- WorkBuddy delegated work uses its own Issue/branch and non-overlapping paths, with a written task definition from Codex.
- WorkBuddy returns patch SHA, exact changed paths, fixtures, commands, logs, test results, failure coordinates and known limitations.
- Codex reviews and integrates accepted support work into the core branch.
- ChatGPT's G1 architecture branch remains separately owned; Codex supplies interface feedback through Issue/PR comments or a separate non-overlapping task.
- Every endpoint follows repository署名、PR、证据和连续交接规则.

## 6. Acceptance boundary

Codex and WorkBuddy remain responsible for all technical verification. The owner continues to judge only the visual output and the complete user-facing software functions, operation sequence and practical design/construction use. Machine metrics and internal technical PASS cannot replace owner visual/use acceptance.


## 2026-12-15 current stage correction
G0 execution is complete and merged to main (PR #58; closure record 11/11 PASS). The active split is now: ChatGPT closes G1; Codex leads G2/G3 core generation; WorkBuddy moves to application-layer implementation after G1 formal release and Engine Port freeze.
