# G1 Canonical Domain Model

All persisted entities have stable UUIDs, schema versions and project revision provenance. Display labels and row order are never used as identity.

| Entity | Core fields | Invariants |
|---|---|---|
| Project | id, schema_version, revision, units, local_frame, source refs | mm; revisioned |
| SourceAsset | id, kind, name, byte_size, SHA-256, provenance, immutable URI | original bytes immutable |
| CADDocument | source asset, source units, adapter/version, entity map | normalized derivative never overwrites source |
| Region | id, project_id, region_code, boundary_id, active flag | per-region settings and generation |
| Boundary | id, outer ring, holes, source asset SHA, source entities/spans, per-ring source mappings, source-to-project transform, validation | every normalized ring edge maps exactly once to an immutable native source span; holes inside correct outer |
| StyleProfile | id/version, source asset SHA, feature model version, descriptors/confidence | exact original image identity; profile immutable once run-bound |
| StyleLibraryEntry | id, display name, source asset SHA, profile ID/version, tags, status | reusable user-level item; archive safely; never destructively remove a profile version referenced by a project/run |
| FabricationSpec | vendor, stock specs, thickness, kerf, allowance, process, min width | vendor values explicit; unknown is null |
| GenerationRun | request hash, engine build, seed, style/fabrication/boundary revisions, tolerance policy ID/version/status/effective values, status | immutable provenance |
| Node | id, x/y mm, incident seam IDs | topology identity explicit |
| Seam | id, canonical geometry, endpoint node IDs, adjacent face IDs, provenance | one object per physical shared seam |
| BoundarySegment | id, canonical geometry, source mapping ID, source span index, directed native parameter sub-interval, source direction, transform ID and chord error | immutable imported boundary; source entity handle/type/layer resolve through request provenance; no missing/overlapping intervals |
| StoneFace | id, region, ordered boundary uses, area, genuine effective-edge count, area grade, number class, special flags | closed face; ≥5 genuine effective edges; no fake vertices |
| FaceBoundaryUse | reference kind/id, direction | references one seam or boundary segment; never embeds duplicate seam geometry |
| Adjacency | face A/B IDs, shared seam ID | both faces reference same seam ID |
| FabricationResult | stone ID, stock ID, 2D fit, 3D cut, failure details | separate from batch nesting result |
| NestingPlan | stock instances, placements, waste, utilization, source run | every placement maps to one stone and stock instance |
| QAReport | gate, result, rule version, evidence, failures | PASS/FAIL/NOT VERIFIED |
| NumberPolicy | prefixes, region code, digit rule, W display rule | user-configurable within approved rules |
| NumberAssignment | stone ID, area grade, number class, display code, sequence | unique; stable where possible |
| DetailGroup | detail ID, contour signature, fabrication signature, members | merge only when geometry and fabrication both match |
| DetailSheet | detail IDs, dimensions, annotations, page/layout | derived from current geometry revision |
| StatisticsSnapshot | geometry revision, grade/area/count, W, details, nesting data | exact source revision; stale on dependency change |
| ExportArtifact | type, project revision, run ID, SHA, layer manifest | immutable snapshot |

## Geometry and topology
Region rings are oriented and validated for closure/self-intersection. A region contains one outer ring and zero or more holes/obstacles. Each StoneFace is a planar closed region represented by an ordered cycle of references to canonical seams and immutable boundary segments. The persisted face record includes its computed genuine_effective_edge_count; this is not inferred from arbitrary tessellation vertices and must use the versioned semantic-edge policy bound to the run. A physical seam shared by two faces is stored once; both faces reference its same Seam ID in opposite traversal directions. Nodes are explicit topological vertices. Junction degree is computed from unique incident seam IDs. Four-way/cross junctions are rejected.

The canonical model stores geometry once. It may cache a derived face polygon for display or spatial indexing, but the cache is never authoritative and must be rebuildable from boundary references. No face may own a private copy of a shared seam.

## Grade and numbering semantics
P/M/S are area grades retained by V2.0: target 35/50/15, accepted ranges P 30–40%, M 45–55%, S 10–20%. The generation request carries grade_control_mode. In the current owner-directed visual iteration, style_priority reports ratios without enforcing them; the generator preserves the selected reference's size distribution, adjacency and spatial rhythm rather than distorting shapes to force quotas. enforce_targets applies the V2.0 area targets when explicitly selected/reactivated. Size bands overlap; no exclusive thresholds may be invented.

W is a special numbering/fabrication class. The model keeps area_grade (P/M/S) separate from number_class (P/M/S/W) and special_processing flags so W does not silently disappear from the total-area denominator. Exact W assignment and whether it overrides the display prefix remain an open policy decision.

The display numbering policy preserves the owner requirement to reduce the historical digit length by one zero, but the exact prefix/width/overflow rule must be controlled and tested. Every stone has a unique stable internal ID independent of its display number. Detail drawing IDs are separate from stone IDs.

## Fabrication semantics
FabricationSpec supports multiple vendor stock sizes and process variants. Fields include raw L/W/H, usable L/W/H, finished thickness, kerf, allowance, cutting directions, permitted rotation/mirroring, quantity and vendor identity. Missing thickness, kerf, allowances, usable dimensions or process data remain missing and cause affected checks to return NOT VERIFIED.

Three separate checks exist: individual 2D contour fit, thickness/3D cutting feasibility and whole-batch multi-stock nesting. Bounding-box fit alone is insufficient. Detail grouping requires matching contour within approved geometric tolerance AND matching fabrication signature.

## Edits, revisions and invalidation
Edits are atomic commands with before/after revision hashes and affected entity IDs. A shared seam edit updates all incident faces. Geometry changes invalidate topology, design QA, fabrication, grade summary, affected numbering, details, nesting, statistics and exports. A non-geometric sheet layout change invalidates only delivery artifacts. The dependency graph is specified in PROJECT-PACKAGE.md.

## Serialization and evolution
All persisted payloads have schema_version. Additive optional fields are backward-compatible within a major version. Breaking changes increment major schema version and require a tested migration. Unknown required enum values are rejected; unknown optional metadata is preserved. Geometry-bearing payloads declare units and coordinate frame at the document envelope; mixed-unit payloads are invalid.


## Native CAD provenance
A BoundarySegment is traceable through the immutable request: source asset SHA → entity handle/type/layer → source span/part/parameter domain → normalized ring-edge mapping → result parameter sub-interval. Entity handles or sampled display polylines alone are not sufficient provenance.


## Seed execution identity
GenerationRun binds the requested seed in the immutable request; seed_execution stores requested_seed, effective_seed and every ordered attempt (seed, returncode, pass). A bounded deterministic retry uses a versioned recovery policy and terminates at its first passing attempt; failed/cancelled history is retained. Replay uses the recorded effective seed and policy. No seed selection by visual preference or hidden failures.
