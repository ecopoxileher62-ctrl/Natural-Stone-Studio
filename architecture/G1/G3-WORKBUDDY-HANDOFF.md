# WorkBuddy G3 Handoff — General Core Generation Engine

## 1. Assignment
WorkBuddy is assigned G3: General Core Generation Engine under the current repository roadmap. This is not a desktop UI assignment. The G1 application architecture is documented separately; full UI/application integration remains a later stage.

G3 may begin only after G0, G1 and G2 dependencies are formally released. Codex owns G0 and G2. ChatGPT owns G1. WorkBuddy owns G3 implementation and its technical evidence.

## 2. Required inputs
- Approved G0 recoverable source baseline and reuse/reject matrix.
- G1 API, geometry/topology, project-data and QA contracts in this directory.
- G2 mathematical models, chosen route, feasibility evidence, failure cases and complexity estimate.
- Current V2.0, DECISIONS.md, current A/B/C/D/E original image register and reference hashes.
- G3 Issue/branch created from then-current main; one writer for engine source paths.

Do not begin from a guessed old source tree. Do not copy a historical failed generator as the new core. Use only G0-approved reusable components.

## 3. G3 implementation modules
Implement behind the versioned Engine Port:
1. CAD boundary normalization/validation adapter.
2. Canonical region/face/node/seam/boundary-segment domain and topology validator.
3. Global continuous layout engine.
4. Natural stone shape synthesis layer selected by G2.
5. Shared-seam coordinator guaranteeing one canonical seam object.
6. Generation-stage P/M/S allocation and constraint feedback.
7. Generation-stage fabrication constraint hooks using G2 model; full manufacturer/batch integration may be completed in G5 but the contract must not be bypassed.
8. Design quality validator and machine-readable diagnostics.
9. Deterministic run/provenance and replay support.
10. Canonical result serializer (nodes, seams, boundary segments, faces, adjacency) and engine API compatibility tests.

G3 does not select a new algorithm independently of G2. Any material change to the selected model is documented as a technical decision and tested against G2 evidence before implementation diverges.

## 4. Hard invariants
- mm/project-local XY; source boundary immutable during generation.
- one canonical shared seam ID/object referenced by adjacent faces.
- all faces closed; coverage complete; overlap/void zero within declared tolerances.
- each stone ≥5 genuine effective edges; no fake vertices.
- no triangles, regular quadrilaterals, sharp wedges, narrow slivers, dumbbells, severe necks, four-way/cross junctions or long continuous seams.
- natural organic contours: moderate angular character, local straight sections, curves and natural bends; avoid pebble/bubble, regular honeycomb/grid and repetitive wave patterns.
- default joint 0 mm.
- P/M/S 35/50/15 area target and V2.0 accepted ranges; allocation participates during generation.
- formal geometry evaluation area 120 m². Small fixtures are for unit/algorithm diagnostics only.
- boundary edge stones are not exempt from the ≥5 effective-edge rule.

## 5. Required evidence
- Unit and property-based geometry/topology tests.
- Positive and negative fixtures with input hashes.
- 120 m² results for required boundary classes: rectangle, curved, L, U, narrow, concave, hole/obstacle and multiple disconnected regions.
- Multiple deterministic seeds and replay comparison.
- Metrics for coverage, overlap, void, area conservation, face closure, edge count, junction degree, shared-seam uniqueness, grade areas, boundary failures and fabrication constraint outcomes.
- All failures retain entity IDs, coordinates and diagnostic artifacts.
- Runtime/performance environment and commands recorded.
- No visual PASS claimed before G4 owner review; no fabrication/delivery PASS claimed before G5.

## 6. Prohibited shortcuts
No direct Voronoi/triangulation output as final stone shapes; no fake vertices; no relaxing edge-count or forbidden-form rules; no ignoring fabrication constraints; no deleting failed pieces to fake coverage; no seed cherry-picking; no image substitution; no direct main pushes; no undocumented API changes.

## 7. Handoff to later integration
Deliver engine package, version/build SHA, API compatibility tests, sample requests/results, deterministic fixtures, error catalogue, metrics reports, failure samples, runtime instructions and integration notes. The later application layer must call the public Engine Port only; it must not import engine internals.
