# WorkBuddy G3 Support Handoff — Codex-led General Core Generation Engine

## 1. Assignment
WorkBuddy is the supporting execution endpoint for the Codex-led G3 general core generation engine. It is not the independent G3 owner and this is not a desktop UI assignment. The G1 application architecture is documented separately; full UI/application integration remains a later stage.

G3 may begin only after G0, G1 and G2 dependencies are formally released. Codex leads G0/G2/G3 and owns core algorithm, visual-critical geometry and final technical integration. ChatGPT owns G1 architecture/contracts. WorkBuddy executes only bounded, non-overlapping subtasks delegated by Codex, and returns evidence/patches for Codex-led review and integration.

## 2. Required inputs
- Approved G0 recoverable source baseline and reuse/reject matrix.
- G1 API, geometry/topology, project-data and QA contracts in this directory.
- Codex-approved G2 mathematical models, chosen route, feasibility evidence, failure cases and complexity estimate.
- Current V2.0, DECISIONS.md, current A/B/C/D/E original image register and reference hashes.
- Explicit Codex delegation defining the support task, allowed paths, acceptance criteria and handoff target.
- A separate WorkBuddy Issue/branch created from the then-current approved base; one writer per Issue/branch and no overlapping core paths.

Do not begin from a guessed old source tree. Do not copy a historical failed generator as the new core. Use only G0-approved reusable components. Do not spend WorkBuddy effort recreating Codex's completed mathematical research.

## 3. Permitted support work
WorkBuddy may implement or execute only tasks explicitly delegated by Codex, including:
1. Test harnesses, fixtures and property-based test scaffolding.
2. Regression/performance test execution, batch runs and structured result summaries.
3. CAD/file adapters and serializers whose behavior is already specified.
4. Non-core scaffolding, package/build scripts and developer tooling.
5. Bounded non-core engine components where Codex has specified the algorithm and interface.
6. Documentation, diagnostics, failure sample collection and reproducible evidence bundles.
7. Packaging and integration preparation.

WorkBuddy may propose an improvement to the core algorithm, but must submit it as a documented proposal with a minimal reproducible fixture and evidence. It must not implement or merge that proposal without Codex's explicit technical acceptance.

## 4. Core ownership boundaries
Codex retains final technical ownership of:
- Core algorithm selection and mathematical model.
- Natural-stone shape synthesis and style-conditioned geometry.
- Visual-critical parameters, contour generation and adjacency/meshing behavior.
- Shared-seam topology and changes that can alter face boundaries or junction behavior.
- Engine API changes that affect G2/G3 compatibility.
- Acceptance/integration of any WorkBuddy patch that can materially change generated visual output.

WorkBuddy must not independently select a new algorithm, replace Codex's approved route, tune visual parameters to chase a metric, weaken a hard geometry rule, or choose the best-looking seed while hiding failures.

## 5. Hard invariants for every delegated task
- mm/project-local XY; source boundary immutable during generation.
- One canonical shared seam ID/object referenced by adjacent faces.
- All faces closed; coverage complete; overlap/void zero within declared tolerances.
- Each stone ≥5 genuine effective edges; no fake vertices.
- No triangles, regular quadrilaterals, sharp wedges, narrow slivers, dumbbells, severe necks, four-way/cross junctions or long continuous seams.
- Natural organic contours: moderate angular character, local straight sections, curves and natural bends; avoid pebble/bubble, regular honeycomb/grid and repetitive wave patterns.
- Use a reusable Style Library profile only when the project pins its exact source-image SHA and profile version; never silently follow later library edits.
- Default joint 0 mm.
- Preserve the selected reference's size distribution, adjacency/interlock and spatial rhythm. Current visual iteration uses style_priority (P/M/S ratios reported/advisory); enforce_targets applies V2.0 35/50/15 only when explicitly selected/reactivated. Do not force ratios by distorting shapes or creating artificial clusters.
- Formal geometry evaluation area 120 m². Small fixtures are for unit/algorithm diagnostics only.
- Boundary edge stones are not exempt from the ≥5 effective-edge rule.
- No visual PASS claimed before G4 owner review; no fabrication/delivery PASS claimed before G5.

## 6. Required evidence
For each delegated task, return:
- Exact input/fixture hashes and source commit SHA.
- Commands, environment, dependency versions and actual run logs.
- Positive and negative samples; no best-seed-only reporting.
- Machine-readable metrics and failure entity IDs/coordinates.
- Patch commit SHA and changed-path list.
- Tests actually run, PASS/FAIL/NOT VERIFIED, known limitations and rollback instructions.
- Clear note whether any output can affect core geometry/visuals and therefore needs Codex acceptance.

## 7. Prohibited shortcuts
No direct Voronoi/triangulation output as final stone shapes; no fake vertices; no relaxing edge-count or forbidden-form rules; no ignoring fabrication constraints; no deleting failed pieces to fake coverage; no seed cherry-picking; no image substitution; no direct main pushes; no undocumented API changes; no parallel writes to Codex's core branch.

## 8. Handoff
Return the delegated component/patch, test and fixture evidence, runtime commands, failures and artifact hashes to Codex. Codex assembles and accepts the integrated engine package, version/build SHA, API compatibility tests, deterministic fixtures, error catalogue, metrics reports and integration notes. The later application layer must call the public Engine Port only; it must not import engine internals.
