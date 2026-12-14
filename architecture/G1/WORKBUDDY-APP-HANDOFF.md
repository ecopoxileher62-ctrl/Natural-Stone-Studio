# WorkBuddy Application Handoff (after G1/G0 release)
Planned application workstream; not permission for product-source edits before gates.

1. APP-01 Shell/project lifecycle: desktop shell, new/open/save/save-as, manifest, autosave, crash recovery, revisions, undo/redo.
2. APP-02 CAD intake: DXF preview, unit choice, closed rings/holes/multi-region recognition, validation, immutable source, normalized derivative; DWG via converter adapter.
3. APP-03 Reference library: user images, immutable bytes/hash/provenance, independent A-E profiles, one-style-per-run and profile history.
4. APP-04 Material catalog: vendor stock templates and custom stock; dimensions, process, thickness, kerf, allowance, minimum usable width; unknown values unset.
5. APP-05 Generation workspace: engine handshake, request builder, job queue/progress/cancel, preview, run history and replay.
6. APP-06 QA/edit: three independent dashboards, stone selection, local edit/reflow, shared-seam transaction orchestration, undo/redo, invalidation and re-check.
7. APP-07 Delivery: P/M/S/W numbering, detail grouping/dimensions, quantities, nesting report, DXF/CSV/XLSX/PDF export and manifest.
8. APP-08 Full workflow acceptance: complete V2.0 user-facing function matrix, sample projects, step-by-step guide and runnable installer.

Rules: depend only on G1 engine port; no engine private imports; CAD converters/exporters/storage/transport behind adapters; UI widgets never mutate geometry; exports bind to exact revision/run; failed/NOT VERIFIED states visible; original CAD/images immutable.

First vertical slice after gates: new project → import DXF rectangle → review boundary → register user style → enter explicit stock spec → call clearly labelled mock engine → display QA states → save/reopen. Mock output is not real algorithm evidence or visual acceptance.

WorkBuddy owns technical tests. Owner judges visual quality and complete practical software use.
