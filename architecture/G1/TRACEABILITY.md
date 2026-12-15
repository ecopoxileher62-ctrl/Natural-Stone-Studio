# G1 V2.0 Traceability Matrix — Expanded

| V2.0 requirement | G1 design artifact | Required implementation/test phase |
|---|---|---|
| §2 six modules M1–M6 and common project data | README, domain model, workflow | G1/G6 |
| M1 §3.1 DXF/DWG, polylines, lines/arcs/curves, multi-region, holes, obstacles | workflow, geometry contract, project package | G3/G6 |
| M1 §3.2 closure, self-intersection, duplicate/overlap, tiny errors, nesting, units, original preservation | geometry contract, QA matrix | G3/G6 |
| M1 §3.3 per-region generation/style/parameters/numbering/statistics | workflow, domain model | G6 |
| M2 §4.1 user image import/library management | workflow, domain model, reusable StyleLibraryEntry and project-pinned profile snapshot | G6 |
| M2 §4.2 contour, size, orientation, seam, adjacency, density/rhythm, boundary analysis | engine API, domain model | G2/G4 |
| M2 §4.3 one primary image per run; no implicit style blending | README, API, QA matrix | G4 |
| M2 §4.4 visual similarity and human review | decision register, QA matrix | G4 owner visual acceptance |
| M3 §5.1 vendor stock L/W/H, thickness, kerf, allowance, usable size, process | domain model, request schema | G2/G5 |
| M3 §5.2 stock constraints participate during generation | engine API, request schema, G3 handoff | G2/G3 |
| M3 §5.3 max area/length/width, min width, neck and actual contour fit | API, request schema, QA matrix | G2/G5 |
| M3 §5.4 2D fit, 3D thickness/cut direction | API, QA matrix | G2/G5 |
| M3 §5.5 multi-stock batch nesting, quantity, waste/utilization | API, domain model, QA matrix | G2/G5 |
| M3 §5.6 failure identification, local reflow, no false PASS | workflow, API, QA matrix | G5 |
| M4 §6.1 arbitrary legal boundary + style + stock | API, G3 handoff | G3/G4 |
| M4 §6.2 genuine edges, forbidden forms, organic shape | geometry contract, G3 handoff | G2/G3/G4 |
| M4 §6.3 0 mm default, one shared seam, no four-way/long seams | geometry contract, API | G3 |
| M4 §6.4 P/M/S area target and ranges during generation | request schema, domain model | G2/G3 |
| M4 generation request/result provenance and tolerance policy | ENGINE-API, generate payload schemas, transport envelopes, geometry contract | G2/G3 |
| M4 §6.4 P/M/S grade-control modes and style-first current iteration | request schema, domain model, decision register, QA matrix | G2/G3; visual mode owner-directed |
| M4 §6.5 overlapping dimension bands; no guessed exclusive classes | decision register | G2/G3 |
| M4 §6.6 rectangular/curved/L/U/narrow/concave/obstacle/multi-region boundaries | QA matrix, G3 handoff | G3 |
| M5 §7.1 design/fabrication/delivery gates | API, QA matrix | G3/G5 |
| M5 §7.2 select/edit/resize/reshape/adjacency/local regenerate | workflow, API | G5 |
| M5 §7.3 shared-seam edits, undo/redo and consistency | geometry contract, project package | G5/G6 |
| §8 numbering P/M/S/W, unique IDs, region config, stable local updates | domain model, workflow | G5 |
| M6 §9.1–9.4 detail IDs, detailed dimensions, contour+fabrication grouping, batch sheets | workflow, QA matrix | G5 |
| §10.1–10.4 DXF layers/colors, one PL per seam, uniform lineweight, no dots/degenerate/double strokes, hatchable closed faces, drawing layout | geometry contract, QA matrix | G5 |
| §11 quantities, grades, W, details, stock, utilization, export | domain model, QA matrix | G5 |
| §12 project data, versions, undo/redo, autosave, recovery, consistency | project package | G6 |
| §13 operation sequence, parameter tiers and defaults | workflow | G6 owner use acceptance |
| §14 geometry, visual, fabrication, drawing and test scenarios | QA matrix | G3–G6 |
| §15 independent architecture, technical autonomy and cost control | README, decision register | all gates |
| §16 G0→G1→G2→G3→G4→G5→G6 dependencies | G3 handoff | roadmap |
| §17 final usable product and user acceptance | workflow, QA matrix | G6 |

## Excluded by V2.0
- Seamless base-unit generation, repetition and base-unit export.
- AI-generated or network images used as user references or acceptance baselines.
- Implicit style blending.
- Guessed vendor stock dimensions or undocumented processing assumptions.
- Treating machine visual scores as owner visual acceptance.

## Responsibility boundary
Codex is the primary development and core technical lead for G0, G2, G3 and subsequent core integration. ChatGPT owns G1 architecture and contracts. WorkBuddy supports Codex through bounded, non-overlapping test, adapter, scaffolding, routine non-core implementation, documentation, packaging and evidence tasks; WorkBuddy is not an independent G3 primary owner and cannot change the core algorithm/visual geometry strategy without Codex acceptance. Codex quota is reserved for visual-critical computation, core implementation and decisive technical review. Later complete application integration remains in subsequent roadmap work. This allocation is owner-directed and does not change the meanings of G0–G6 in the repository roadmap.


| CAD source provenance | Geometry contract §2.1, Engine API §4.1, generation request/result schemas | G1 contract + G3/G6 native CAD evaluation |
| Request/result integrity | Engine API §2.1, transport envelopes, semantic validator | G1 contract + runtime worker receiver |
| Project/boundary/style revision binding | Engine API §2.1 and generation-result input_binding | G1 contract + G3/G6 runtime integration |
