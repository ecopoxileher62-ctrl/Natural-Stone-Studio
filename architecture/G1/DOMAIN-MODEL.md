# G1 Canonical Domain Model (Draft)
All entities have UUIDs, schema versions and project revision provenance.

| Entity | Core fields | Invariants |
|---|---|---|
| Project | id, schema_version, revision, units, local_frame | mm; revisioned |
| SourceAsset | id, kind, name, bytes, SHA-256, provenance, immutable URI | originals immutable |
| CADDocument | source asset, source units, adapter/version | derivative never overwrites source |
| Region/Boundary | id, outer/hole role, ordered segments, source refs, transform | closed rings; holes associated to containing outer |
| StyleProfile | id/version, source SHA, feature model version | exact original identity |
| FabricationSpec | vendor, stock specs, thickness, kerf, allowance, process, min width | vendor values explicit; unknown is null |
| GenerationRun | request hash, engine build, seed, style binding, status | immutable provenance |
| StoneFace | id, region, ordered seam refs, area, grade, boundary flag | closed; ≥5 genuine edges at design gate |
| Seam | id, canonical geometry, endpoint node IDs, provenance | one object per physical seam |
| Node | id, coordinate, incident seam IDs, degree | degree from unique seam IDs |
| Adjacency | face A/B IDs, shared seam ID | both faces reference same seam |
| QAReport | gate, result, rule version, evidence, failures | PASS/FAIL/NOT VERIFIED |
| NumberAssignment | stone ID, P/M/S/W class, display code | unique; stable where possible |
| DetailGroup | detail ID, geometry signature, fabrication signature, members | merge only if geometry and fabrication match |
| NestingPlan | stock instances, placements, waste, utilization | every placement maps to stone and stock |
| ExportArtifact | type, project revision, run ID, SHA, layer manifest | immutable snapshot |

Topology is ID-based, not inferred solely from floating-point equality. A face boundary is an ordered cycle of shared-seam IDs and immutable external-boundary segment IDs. Adjacent faces traverse the same seam in opposite directions. Boundary cuts retain source mapping. Geometry edits update incident faces atomically.

P/M/S targets remain 35/50/15 by area with V2.0 tolerances. Size bands overlap; no exclusive thresholds may be invented. W remains a special class/flag until its interaction with P/M/S and area denominator is decided. Single-stone 2D fit, thickness/3D feasibility and whole-batch nesting are separate results.

Edits are transactions with before/after revision hashes and affected IDs. Geometry changes invalidate dependent QA, grade summary, numbering where needed, details, nesting, statistics and exports. Breaking schema changes require a major version and tested migration.
