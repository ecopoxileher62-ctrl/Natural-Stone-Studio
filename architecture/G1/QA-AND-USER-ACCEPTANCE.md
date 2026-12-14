# G1 QA Matrix and Owner Use Acceptance

## 1. Separate responsibilities
Developers own all technical verification: unit/integration/regression, geometry/topology, data consistency, file integrity, stability, performance, compatibility, error handling, recovery and security. The owner does not inspect source code, run scripts or diagnose logs. The owner evaluates visual quality and whether every user-facing function and the complete workflow are practical for real design/construction use.

## 2. M1 — Project and CAD
Developer tests:
- DXF with closed polyline, line/arc boundary, multiple independent regions, holes, tree pits and columns.
- Ambiguous/missing units; verify explicit prompt and exact mm conversion.
- Open boundary, self-intersection, duplicate/overlapping entities, invalid hole containment, tiny sliver region and unsupported entity.
- Verify original CAD bytes/hash unchanged after import, cleanup, edit, save and export.
- Round-trip normalized geometry and source entity mapping.
Owner-visible acceptance: import a representative project, inspect each region/obstacle, understand warnings, approve boundary cleanup without losing original CAD.

## 3. M2 — Reference learning
Developer tests:
- Import current exact A-r2/B-r2/C/D/E originals; compare source SHA to reference register.
- Reject corrupted, unsupported or duplicate-byte images; no network retrieval or generated substitute.
- Confirm each profile stores source SHA, version and feature summary.
- Add, rename/tag, reuse, re-version and archive user style-library entries; protect profile versions referenced by saved projects/runs.
- Reopen a project on another machine and verify its pinned original asset/profile snapshot resolves independently of later library edits.
- Run A, B, C, D and E independently; prove no implicit cross-style leakage.
- Repeated analysis of same image/config returns stable versioned profile or documented deterministic tolerance.
Owner-visible acceptance: select an original image or a saved style-library entry, see its unchanged preview and understandable extracted style summary; reuse it in another project, and choose a different style per region without accidental blending.

## 4. M3 — Material and fabrication inputs
Developer tests:
- Multiple vendor stock sizes in one project; missing dimensions/process/kerf/allowance remain unknown.
- Validate max area, max length/width, minimum effective width, local neck width and thickness.
- Single-stone 2D polygon fit with permitted rotation/mirroring and actual contour, not bounding box only.
- 3D thickness/cutting-direction feasibility.
- Batch nesting with stock quantities, kerf, spacing, waste and utilization.
- Negative cases: impossible piece, insufficient stock quantity, unknown vendor data; must be FAIL or NOT VERIFIED, never false PASS.
Owner-visible acceptance: choose a real stock specification, enter required processing limits, see missing inputs and readable reasons for any stone that cannot be made.

## 5. M4 — Generation engine
Developer tests:
- Formal 120 m² sample plus rectangular, curved, L/U, narrow, concave, tree-pit/hole and multi-region scenarios.
- Coverage, overlap, void, area conservation, face closure, unique shared seam, adjacency and junction-degree checks.
- ≥5 genuine effective edges per stone; no triangles, regular quadrilaterals, sharp wedges, slivers, four-way/cross junctions or long continuous seams.
- Test both grade_control_mode values. style_priority reports P/M/S areas but does not enforce area quotas during the current visual iteration; enforce_targets applies V2.0 ranges during generation. In both modes, preserve the selected reference's size distribution, adjacency and spatial rhythm; never distort shape quality to force ratios or create artificial small-stone clusters/boundary concentration.
- Joint default 0 mm; nonzero joint only when explicitly requested.
- Seed replay and input-hash replay; changed input revisions make old result stale.
- Performance and memory under documented machine conditions.
Owner-visible acceptance: compare the generated 120 m² output to the selected exact original reference image. This is a human visual decision, not a machine PASS.

## 6. M5 — Quality review and editing
Developer tests:
- All three QA gates shown independently; incomplete vendor data never shows fabrication PASS.
- Select/move/reshape/resize stone, edit seam, change adjacency, replace local group, local regenerate and boundary close-out.
- Each edit updates both sides of every shared seam atomically.
- Undo/redo, crash recovery and revision conflicts.
- Verify all dependent QA, numbering, details, nesting, stats and exports become stale/recomputed as required.
Owner-visible acceptance: complete real edits and local regeneration; confirm controls, feedback, undo and resulting design remain usable.

## 7. M6 — Numbering, details, drawings and statistics
Developer tests:
- Unique P/M/S/W IDs; numbering and detail references remain consistent after local edit.
- Detail grouping only for matching contour within approved tolerance and matching fabrication signature.
- Detailed dimensions: max L/W, critical edges, turning points/angles, local min width, thickness, area and curve information.
- DXF layers/colors exactly: 0A-景观主线 ACI 4; OF-填充 ACI 251; 0F-铺装编号 ACI 7.
- Each shared seam emitted once as independent PL/LWPOLYLINE; no duplicate/overlap/disconnected line; complete stone loops are hatchable.
- All seam entities use one consistent lineweight policy; reject POINTs, zero-length segments, duplicate vertices, isolated black dots, degenerate fragments and narrow double-strokes.
- Curved seams have no stray ARC/SPLINE entities on the final seam layer and meet the recorded chord-error tolerance.
- Re-import DXF in target CAD; compare geometry, layers, colors, lineweight, labels and hatch closure. An individual shared seam may remain an open PL; each complete face boundary must close.
- Reconcile all quantity/area/grade/W/detail/stock/nesting statistics to canonical geometry.
Owner-visible acceptance: open drawings, inspect total plan, labels, individual details, dimensions, stock lists and reports; use them as actual construction guidance.

## 8. Project/software lifecycle
Developer tests: create/save/open/save-as; autosave; crash recovery; undo/redo; revision rollback; schema migration; missing asset; corrupted manifest; interrupted write; cancelled job; stale job result; large multi-region project; memory/performance; install/upgrade/uninstall on supported Windows environment.

## 9. Owner full-workflow trial pack
Before asking owner to trial, development team supplies:
- Runnable build/install package and exact version/commit.
- A representative CAD project and original reference image(s).
- A real stock specification or a clearly marked sample specification.
- Step-by-step scenarios for every M1-M6 user-facing function.
- Expected visible result for each step and function checklist.
- Known limitations and recovery instructions.
The owner checks visual result and practical use only. Developer retains responsibility for all technical PASS claims.

## 10. Engine contract fixture tests
The G1 API examples directory contains positive and negative payload and transport-envelope fixtures. The standards-based validator must confirm:
- valid generate payload and request envelope accepted;
- request with min_genuine_edges below 5 rejected;
- production request with a candidate/fixture-only tolerance policy rejected;
- accepted acknowledgement, progress event, completed result envelope and failed/cancelled error envelope accepted;
- valid multi-face result payload accepted;
- result with an unknown QA gate state rejected;
- schema-valid result with a missing endpoint node rejected semantically;
- schema-valid result with a face-area mismatch rejected semantically;
- every seam endpoint resolves to a node and its endpoint coordinate agrees within the request tolerance;
- every face boundary cycle is closed, shared seams are referenced exactly twice in opposite directions, and each seam has exactly one adjacency record;
- boundary segments are referenced once, node incidence matches the seam graph, and all nodes are used;
- face areas match their reconstructed polygons, per-region face area conserves the requested boundary area, and P/M/S summaries reconcile to canonical faces.

The positive geometry fixture is intentionally diagnostic-only, uses a fixture-only tolerance profile, and leaves all QA gates NOT VERIFIED. It demonstrates contract consistency only; its numeric tolerance values are not product defaults and it is not a visual/fabrication acceptance sample.

The operation-payload selector schema also covers capabilities, reference analysis, boundary validation, atomic edit, design validation, 2D piece fit, 3D cut, batch nesting, fabrication aggregation, replay and cancellation. Each operation has both request and result fixtures, plus a negative fixture with a required field omitted. The transport envelope and selected operation payload are validated separately.

### 10.1 Automated contract validation
Run from repository root in Python 3.12:
```bash
python -m pip install "jsonschema==4.24.0"
python3 tools/validate_g1_schemas.py
```
The same command is part of the GitHub governance workflow. It validates Draft 2020-12 payload/envelope schemas, positive/negative fixtures, request/result correlation, approved tolerance-policy gating, endpoint identity, face cycles, shared seam topology, area conservation and P/M/S summary semantics. It does not replace runtime engine execution, full geometric quality checks, fabrication tests, CAD interoperability or owner visual/use acceptance.
