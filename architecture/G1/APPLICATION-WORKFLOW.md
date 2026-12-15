# G1 Application Workflow and User Experience Contract

## 1. Design principle
The software must feel like a paving-design tool, not a developer console. The normal user performs the workflow in V2.0 section 13. Advanced algorithm controls, seeds, tolerances and diagnostics remain hidden in an Advanced/Diagnostics area. The application explains failed checks in plain language and identifies affected stone IDs; it must not ask the owner to inspect code or logs.

## 2. Project workflow states
New → CAD import → boundary review → region configuration → style selection → stock/material setup → generation preview → design QA → fabrication QA → editing/reflow → numbering/details/statistics → delivery QA → drawing/export.

A project can contain multiple independent regions. Each region has its own boundary revision, selected style, fabrication specification and generation run. The project aggregates totals and produces combined outputs while retaining per-region isolation.

## 3. Step-by-step user flow

### Step 1 — Create project
User enters project name and drawing units if not known from source. App creates project ID, local XY frame and initial revision. Units are always normalized to mm internally.

Visible outcome: empty project workspace with CAD import action and saved project status.

### Step 2 — Import CAD
Accept DXF natively. DWG uses a replaceable converter adapter and clearly reports converter/version and unsupported entities. Show import preview and entity/layer summary. Identify closed regions, holes, tree pits, columns, building obstacles and separate paving areas. If units are ambiguous, ask the user; never guess silently.

Boundary checks: open rings, self-intersections, duplicate/overlapping entities, invalid nesting, tiny spaces and unsupported curves. Show original source and normalized boundary overlay. User may approve a derivative cleanup, but original CAD remains immutable and restorable. Preserve exact outer boundary unless user explicitly edits it.

Visible outcome: region list, each region area, holes/obstacles and validation warnings; invalid regions cannot proceed as production input.

### Step 3 — Configure regions
For each region independently, allow generation enable/disable, style, stock spec, thickness, joint width, grade targets and relevant limits. Permit different regions in one project to use different styles and fabrication specs. Allow copy-settings-to-selected-regions, but never silently blend style profiles.

Visible outcome: per-region status showing mandatory inputs complete or missing.

### Step 4 — Select or learn a style
Import the exact user image. Preserve original bytes and SHA-256. Add it to the reusable Style Library with a user-editable display name/tags, then create a versioned profile by extracting shape, size, orientation, curvature/line type, adjacency, density/rhythm and boundary descriptors. Allow the user to reuse a saved profile in later projects, create a new profile version when re-learning, and archive an entry without destroying versions already referenced by a project/run. The project pins an immutable profile/image snapshot. Show the original image unchanged beside a feature summary. A/B/C/D/E profiles remain independent; one main image/profile is bound to each run. If learning confidence is weak, mark profile incomplete and explain why.

Visible outcome: style card with original preview, source hash, profile version and extracted descriptors. Never substitute AI-generated or network images.

### Step 5 — Configure stock and processing
Select one or more actual vendor stock specs, or enter a user-defined specification. Required inputs include stock L/W/H, usable dimensions, finished thickness, process/cut directions, kerf, allowance, quantity and permitted rotation/mirroring where known. Set max area/length/width, minimum effective width and minimum neck width where required.

Do not prefill universal vendor dimensions. Unknown fabrication inputs remain visibly incomplete. Production generation must not claim fabrication feasibility with missing mandatory stock data. Internal geometry-only diagnostics are clearly labelled non-production.

Visible outcome: fabrication readiness summary with known/missing parameters and selected stock variants.

### Step 6 — Set paving parameters
Basic: selected style, stock spec, thickness, max area/length/width, min effective width, grade target and joint width.
Professional: kerf, allowance, neck-width policy, line/shape controls and annotation profile.
Advanced: seed, algorithm diagnostics and tolerance policy; hidden by default.
Default joint width is 0 mm. V2.0 P/M/S targets remain available with 35/50/15 and accepted ranges. Current visual-first mode is style_priority: report grade areas but do not force the percentages; preserve the selected reference's size distribution, adjacency/interlock and spatial rhythm. enforce_targets is available when the owner/user explicitly reactivates ratio enforcement. The application must not expose a control that disables hard geometry constraints.

### Step 7 — Generate
Application snapshots all input revisions and builds a versioned request. Engine returns job ID and progress. User may cancel. A cancelled or failed run is not promoted as current result. When generation completes, verify input revision still matches; if not, retain output as history and mark stale.

Visible outcome: plan preview, block count/area summary, selected style binding, stock binding, run provenance and explicit QA state.

### Step 8 — Review three quality gates
Show separate panels:
- Design: coverage, overlaps, gaps, edges, forbidden shapes/junctions/seams, boundary quality, grade distribution and visual preview.
- Fabrication: single-stone 2D fit, thickness/3D feasibility and batch nesting.
- Construction delivery: IDs, details, annotations, DXF topology/layers and report consistency.
Each item is PASS/FAIL/NOT VERIFIED, with affected IDs and readable reason. Never combine these into one green badge if one gate is unresolved.

### Step 9 — Edit and locally regenerate
Allow select stone, move/reshape shared seam, adjust stone size/outline, change adjacency, replace a local group and optimize boundary closure. Edits are atomic; adjacent faces share the same seam update. Show affected area and list downstream data that will be invalidated. Undo/redo is always available. Re-run affected quality checks before marking result current.

### Step 10 — Numbering, details and statistics
Generate unique P/M/S/W numbers, region codes and detail IDs. Preserve unaffected numbers through local edits where possible. Group identical outlines only if fabrication signatures also match. Generate detailed dimensions, including max length/width, critical edge lengths, vertices/angles, local minimum width, thickness, area and curve information as applicable. Statistics are recomputed from current geometry, never stale caches.

### Step 11 — Export and delivery
Export paving total plan, numbering plan, stone detail sheets, detail index, quantity statistics, stock/nesting sheets, processing exceptions and standard DXF. DXF layers/colors match V2.0. Each shared seam is one independent PL entity; face loops must be closed and hatchable. Export manifest records project revision, generation run, files, hashes, units and layer map.

## 4. User-visible status vocabulary
- Ready: required inputs exist.
- Needs attention: warnings or missing optional settings.
- Blocked: invalid boundary or missing mandatory production inputs.
- Running / Cancelling.
- Result available: preview only until QA state is reviewed.
- PASS / FAIL / NOT VERIFIED for each independent gate.
- Stale: source inputs changed after run.
- Exported: immutable delivery snapshot created.

## 5. Error handling
Every blocking error includes what failed, where it failed, affected region/stone IDs, whether the user can fix it, and the next safe action. Keep technical trace IDs available in diagnostics but do not expose them as the primary message. Never silently repair source CAD, delete failed stones, or downgrade a hard constraint.
