# G0 boundary-first kernel feasibility checkpoint

2026-12-14. Codex Desktop Windows, session 01a272d5, parent #6. Core baseline is PR #43 commit `096fa1cc7ee4e46269d64886e279bf0518150e61`. A-field 1.0 remains unchanged. Role allocation and subsequent direction were read from #44 and #45, including G1 geometry, decision, Codex/WorkBuddy handoff and review documents. G0 and later gates remain NOT VERIFIED.

## Core implementation and experiment bounds

`prototype.py` computes capacity-weighted partitions inside the actual polygon, including a hole. Half-plane cells are scaffolding only. The capacity Jacobian uses shared-boundary lengths divided by twice seed distance. A backtracking step rejects empty cells and increasing capacity error. The boundary is supplied before partitioning, rather than clipping finished paving.

The canonical network is noded once. A learned A shoulder profile is generated once per shared seam. Version 1 checks global reconstruction after each proposal. Version 2 additionally scores both incident faces using the two existing candidate semantic-edge counters, selects a shoulder/reflection/straight variant, and runs exactly two deterministic sweeps. It changes actual geometry and never rewrites edge counts. Final global reconstruction independently checks face count, fragments, coverage, overlap, outside area and validity. These checks are useful reusable primitives, but are not a released general engine.

The preregistered experiment used seed 43 on rectangle, L and hole fixtures, followed by 44/45 independent validation. Each case was capped at 60 seconds, with a 40-second scaffold budget, 20 capacity iterations and two versions maximum. No seed search occurred. All twelve executions are preserved. Reported kernel time totals approximately 17.08 seconds, excluding interpreter startup and dependency preparation. Account quota and monetary usage were not supplied.

## Actual results and limits

All twelve networks passed the recorded global geometric reconstruction checks. Version 1 had 10/10/2 faces outside the candidate effective-edge range for rectangle/L/hole. Version 2 seed 43 reduced these to zero. Independent seeds 44/45 still left one four-edge face in each hole case. The six independent samples additionally have 6/5, 4/2 and 3/7 faces flagged by the historical width/aspect classifier for rectangle, L and hole respectively.

The early `candidate_pass` values in `v2-*` reports cover geometry, node degree and candidate edge counts only. Those reports predate width/aspect reporting. Missing `legacy_classifier_risks` fields mean NOT MEASURED, not zero risk. They do not establish full shape, fabrication or visual PASS. Later reports include that classifier and all six reject the candidate. The classifier thresholds remain historical diagnostic settings, not approved manufacturer constraints or production tolerances.

The diagnostic preview still shows a cellular rhythm, shallow interlock and some narrow boundary pieces. It is not a visual acceptance sample. The prototype supports only three synthetic polygon fixtures and the pinned A profile. Curved boundaries, U shapes, narrow corridors, multiple disconnected regions, other styles, fabrication input feedback, neck and wedge checks, deterministic CAD round-trip and full API integration remain unverified. Diagnostic DXF uses the default layer and has no numbering or construction deliverables.

## Core decision and next implementation direction

Retain boundary-first capacity solving, unique seam ownership and two-face curve allocation as G0 candidate components. Reject the current combined prototype as a final generator. The independent failures show that seam curvature alone cannot repair the layout's boundary width and adjacency problems. Stop curve tuning and seed trials on this version.

The next Codex core task must co-design boundary-neighbour positions, cell capacity and junction placement with minimum usable width, corner/neck risks and caller-supplied fabrication envelopes before selecting seam shapes. Preserve the original boundary and confirmed A baseline. Any new feasibility route needs a fresh bounded hypothesis and the same failed 44/45 cases as mandatory regressions. Do not solve this by clipping completed stones, inserting fake vertices, relabelling grades, stretching accepted samples or suppressing failed seeds. P/M/S remains advisory in current style_priority mode. Do not start production G3 before G0/G1/G2 release.

## Verification and WorkBuddy scope

`test_prototype.py` has five passing tests covering orientation-equivalent partitions, open seams, overlaps, missing coverage and hole intrusion. Its initial positive fixture was corrected to supply a genuinely noded boundary; polygonization requires endpoint noding. A-field's existing three lock tests also pass with the exact five locked runtime package versions.

WorkBuddy support is bounded by Issue #47. It may independently verify and replay outputs, collect failures and CAD evidence, and prepare tooling under `development/records/G0-BOUNDARY-SUPPORT/**`. It may not edit this core, thresholds, A lock, style profiles, API, algorithm route or stage acceptance. Core-impacting proposals require Codex review. Codex quota exhaustion does not transfer algorithm-selection authority. A handoff prompt will be assembled when the user requests the switch.

Evidence ZIP contains all twelve actual geometry/DXF/report sets and the geometry-derived preview. `evidence-manifest.json` records each member's byte count and SHA-256. Extract to a fresh directory. The source, tests and manifest remain ordinary Git files. No original reference assets were replaced.

Run from this directory with Python 3.12 and the locked runtime on PYTHONPATH.

```text
python -m unittest -v test_prototype
python prototype.py --case rectangle --seed 43 --joint --output NEW_EMPTY_DIRECTORY
```

The CLI returns failure for rejected candidates. Never replace an existing output directory. Runtime preparation on this endpoint used workspace-local packages. A stalled pip cache write was diagnosed with a bounded stack trace and installation succeeded with caching disabled. No additional paid model, API or cloud compute was used.
