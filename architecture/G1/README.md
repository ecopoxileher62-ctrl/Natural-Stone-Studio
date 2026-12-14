# G1 Architecture Contract (Draft)
Issue #44 | Base ae55448d3b9b62516a35b4a336c1e72f2ba959b4

## Direction
Natural Stone Studio is a desktop application around a replaceable, versioned local geometry engine. The application owns user workflow, projects, CAD adapters, reference/material libraries, editing orchestration, QA presentation, numbering/details/statistics and exports. The engine owns geometric synthesis, topology, shared seams and geometry/fabrication diagnostics. No UI imports engine internals.

## Layers
Desktop UI/workflow → application services → versioned ports/adapters → domain model → geometry engine. Persistence stores project manifests, immutable source assets, normalized boundaries, versioned results, command history, QA reports and export manifests.

## M1-M6
- M1 Project/CAD: new/open/save, DXF import, DWG converter adapter, unit/scale checks, holes, multiple regions, boundary preview; preserve original CAD.
- M2 Reference/Style: user image import, SHA-256/provenance, independent A-E profiles, custom profiles, one selected style per run.
- M3 Material/Fabrication: vendor stock library, block L/W/H, thickness, kerf, allowance, usable dimensions, process/orientation and minimum width. Unknown vendor values stay unset.
- M4 Generation: request builder, capabilities handshake, job progress/cancel, preview, run history and replay.
- M5 QA/Edit: three independent gates, stone selection, atomic local edit/reflow, shared seam coordination, undo/redo and invalidation.
- M6 Delivery: P/M/S/W IDs, detail IDs/grouping, detailed dimensions, statistics, nesting sheets, DXF/CSV/XLSX/PDF exports.

## Hard contracts
Geometry uses millimetres and project-local XY; source CAD transform/entities and original bytes are preserved. A physical shared seam is one canonical entity with one stable ID referenced by both adjacent faces. One original image/style profile per run by default, bound to source SHA and profile version. Fabrication constraints are generation inputs, not only post-checks. Design, fabrication and construction-delivery QA are separate PASS/FAIL/NOT VERIFIED gates. Project revisions, undo/redo, cancellation, replay provenance and stale-data invalidation are explicit.

## Work split
Codex owns G0 now and G2 mathematical models/prototypes after G1 contract freeze and G0 release. WorkBuddy receives application implementation after G1; it must use this engine port, not recreate geometry algorithms. Current roadmap defines G3 as the general core generation engine, not desktop application; track WorkBuddy as APP-DEV unless owner explicitly renames phases.

## Open decisions
Effective-edge counting/tolerances; P/M/S overlapping size-band classification; W area-denominator semantics; angle/neck/curvature/aspect thresholds; vendor stock/process parameters; DWG conversion choice; visual goal discrepancy (recent owner direction 80–90%, while V2.0/DECISIONS state 70–80%). Do not silently guess or change product authority. G1 is DRAFT, not PASS. G0 remains NOT VERIFIED. No product source or recovery archive modified.
