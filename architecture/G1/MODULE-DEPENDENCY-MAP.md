# G1 Module Dependency and Data Flow Map

## 1. Module dependency matrix

| Module/service | Reads | Writes/produces | Must not depend on |
|---|---|---|---|
| M1 Project/CAD | source CAD, project settings, units | immutable source asset, normalized boundary, region records, source entity map | generation internals, style-learning internals |
| M2 Reference/Style | original user image, user style library, analysis settings | immutable asset, reusable StyleLibraryEntry, versioned style profile and confidence | CAD writer, fabrication optimizer |
| M3 Material/Fabrication | vendor stock catalog, process inputs, project limits | versioned FabricationSpec and readiness report | UI canvas, drawing layout |
| M4 Generation workspace | M1 boundary, M2 style, M3 fabrication, user parameters | Engine Port request, job state, canonical result snapshot | engine private implementation |
| Geometry engine | versioned request and immutable assets | nodes, seams, boundary segments, faces, adjacency, metrics | UI, project persistence, export layout |
| M5 QA/Edit | canonical result, fabrication spec, edit commands | independent gate reports, atomic edit result, invalidation set | direct file export mutation |
| M6 Numbering/Details/Stats | current canonical geometry, QA, fabrication result | number registry, detail groups/sheets, statistics, delivery checks | engine internal geometry classes |
| Export adapters | approved current project revision and delivery models | DXF/CSV/XLSX/PDF snapshots + manifest | mutable live project state |
| Project repository | application domain records, assets, revisions | immutable snapshots, manifest, journal, recovery data | direct UI widget state |

Dependencies are directional. The engine returns data through the public contract; the application maps it into project persistence. No module may import a downstream module to call back into itself.

## 2. Required data flow

1. CAD adapter stores original source asset and produces normalized regions with source mappings.
2. Reference service stores the immutable original image in the reusable Style Library, verifies hash, creates a versioned StyleProfile and pins a profile snapshot into the project/run.
3. Material service creates a versioned FabricationSpec from explicit vendor/user data.
4. Generation controller snapshots exact revisions, the single selected style, stock/process inputs and an approved tolerance policy, then sends one engine request for each configured region/run. The transport envelope carries protocol/request IDs; the generate payload carries all generation parameters.
5. Engine validates inputs, performs layout/shape/topology synthesis, applies generation-stage constraints and returns canonical result plus an immutable echo of all input revisions and effective tolerance values.
6. QA orchestrator runs design, fabrication and delivery checks independently.
7. Edit service submits atomic geometry commands through the engine port; project command journal records the returned new revision.
8. Numbering/detail/statistics services consume only current canonical geometry and relevant fabrication/QA revisions.
9. Export adapters consume a frozen delivery snapshot and write immutable outputs with hashes.
10. Project repository records output manifest and invalidates any derivative whose source revision changes.

## 3. Data ownership
- Original CAD and reference-image bytes: Project Repository asset store, immutable.
- Normalized CAD and canonical paving geometry: domain records with explicit source mapping and revisions.
- Geometry/topology calculation: engine; authoritative output serialized through the engine contract.
- Numbering/detail IDs and sheet layout: application delivery services.
- QA truth: gate report bound to exact input/run/rule revisions; no UI may alter a PASS result.
- Export files: immutable artifacts bound to one project revision.
- User-visible preview: derived cache only; it never becomes authoritative geometry.

## 4. Forbidden dependency patterns
- UI widget → private engine class/function.
- Engine → Qt/UI, project DB, CAD display, Excel/PDF renderer.
- Numbering → mutable display row order as identity.
- Detail grouping → bounding-box-only equality.
- Exporter → regenerate or mutate live geometry while writing.
- QA panel → combine three gate states into one PASS if any gate is FAIL/NOT VERIFIED.
- Local edit → update only one side of a shared seam.
- Background job → promote output after its input revision became stale.

## 5. Region isolation
Each region has its own boundary, style, fabrication specification, parameter set and generation run. One project may contain several styles and stock specs, but each individual generation run binds exactly one primary style. Project-level statistics aggregate region results only after each region result is current and validated.

## 6. Failure propagation
A failed M1 boundary validation blocks M4 production generation for that region. A missing M2 style profile blocks style-conditioned production generation. Missing mandatory M3 stock inputs prevent fabrication PASS and may permit only explicitly labelled geometry diagnostics. M4 failure never flows to numbering or construction export as an accepted result. M5 edits invalidate all dependent M6 artifacts. Export failure does not mutate the source project or accepted geometry.


## 7. Development ownership and support boundaries
- Codex is the primary development/technical lead for G0, G2, G3 and later core integration. It owns the chosen algorithm, visual-critical shape synthesis, core geometry and acceptance of core-impacting changes.
- WorkBuddy is a support endpoint delegated by Codex. It may own a bounded support Issue for test harnesses, fixtures, adapters, scaffolding, routine non-core components, regression/performance execution, packaging and evidence collection. It may not independently alter the core algorithm, style-conditioned shape synthesis, shared-seam topology or engine contract.
- ChatGPT owns G1 architecture and contracts. It does not create a competing production generation route.
- The owner accepts visual results and complete user-facing software operation; developers retain all technical verification duties.
- Codex quota is reserved for high-value visual/algorithm computation, core implementation and decisive technical review. WorkBuddy/scripts absorb repeatable low-risk work. No paid quota expansion without explicit owner approval.
- One Issue/branch has one writing owner. WorkBuddy delegated work must use separate Issues/branches and disjoint paths. Codex leads integration of accepted support patches.
