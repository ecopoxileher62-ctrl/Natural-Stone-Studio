# WorkBuddy Application-Layer Development Handoff — Future G6 Track

## 1. Assignment and authority
The owner's original intent was Codex-led generation-algorithm development with WorkBuddy helping build the software application. The confirmed hierarchy is:
- **Codex:** primary development endpoint and overall core technical lead; owns G0, G2, G3 core generation, visual-critical geometry, core algorithm decisions and core integration.
- **WorkBuddy:** may own bounded application-layer modules on separate Issues/branches after G0/G1 are formally released and the G1 Engine Port contract is frozen. This is application implementation under Codex's technical leadership, not independent generator ownership.
- **ChatGPT:** G1 architecture and contracts; Codex reviews cross-boundary compatibility and core-impacting integration.
- **Owner:** visual output and complete user-facing function/operation/construction-use acceptance; no code review or debugging.

This is a future work package. It does **not** authorize application source changes while G0 remains open.

## 2. Entry conditions
1. G0 baseline/dependency gate PASS.
2. G1 architecture PASS and Engine Port v1.0 frozen after Codex review.
3. Codex approves a bounded WorkBuddy application Issue with base SHA, allowed paths, acceptance criteria and integration owner.
4. Separate branch; no overlap with Codex core-engine paths.
5. Use a mock Engine Port where G3 runtime is not ready; do not invent engine behavior.

## 3. Permitted application-layer scope
- Desktop shell, navigation, project workspace and user-facing state model.
- New/open/save, project revisions, autosave/recovery and readable error handling.
- CAD import preview, region/holes/obstacles display, unit confirmation, source preservation and CAD adapter integration.
- Reusable Style Library: original image import/preview, name/tag, profile version, reuse/archive, source hash and pinned snapshot display.
- Material/vendor stock forms, missing-input warnings and processing settings.
- Basic/professional/advanced parameter panels; hard geometry constraints cannot be disabled.
- Engine Port request assembly, progress/cancel, run history and stale-result warnings.
- Separate design/fabrication/construction-delivery QA panels with PASS/FAIL/NOT VERIFIED and affected stone IDs.
- User-facing edit commands, undo/redo and local-regeneration workflow, without implementing geometry algorithms.
- P/M/S/W numbering, detail sheets, dimensions, quantity/statistics reports and export orchestration.
- Packaging, installation workflow, user documentation and application-level regression tests.

## 4. Non-negotiable boundaries
- Use only the versioned public Engine Port; never import engine internals.
- Do not implement or alter shape synthesis, layout algorithms, shared-seam topology, geometry tolerances or visual metrics.
- Do not weaken hard constraints, alter reference images, or substitute generated/network images for owner originals.
- Do not invent stock defaults, vendor data, semantic-edge thresholds or unresolved numbering rules.
- Do not claim QA PASS from UI state alone; display engine evidence and gate state.
- Any Engine Port/schema change requires a separate proposal and Codex acceptance.
- WorkBuddy may own a bounded application branch, but Codex remains overall technical lead and reviews compatibility/integration.

## 5. Test and evidence
UI state transitions; project persistence/reopen/revision/undo/redo/autosave/recovery; CAD import/source immutability/units/holes/multi-region; Style Library lifecycle and pinned snapshots; Engine Port contract tests with mocks then real-engine integration; DXF layer/color/lineweight/hatch round-trip; performance/memory/install/upgrade/uninstall; exact commits, dependencies, commands, hashes, PASS/FAIL/NOT VERIFIED and rollback.

## 6. Parallelism and release
After G0/G1 release, bounded application modules may proceed in parallel with Codex G2/G3 only when they consume frozen contracts and do not assume unfinished engine behavior. Use mocks for unavailable operations. Full integration, stability, installation and release remain G6; app work cannot bypass G2/G3/G4/G5 or owner visual/use acceptance.
