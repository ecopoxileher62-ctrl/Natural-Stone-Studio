# G1 Geometry, Coordinate and Topology Contract

## 1. Coordinate frame and units
- Canonical project geometry is planar XY in millimetres.
- Each project stores a project-local origin and an explicit affine transform between source CAD coordinates and project coordinates.
- Source units are read from CAD metadata where reliable; if absent or ambiguous, require explicit user selection. No silent unit guessing.
- Convert input into mm once at the CAD adapter boundary. Every downstream request/result declares units and coordinate-frame ID.
- Use IEEE-754 binary64 for computation. Serialize decimal coordinates with round-trip-safe precision. Do not round geometry globally for display or export.
- Precision/tolerances are named, versioned policies. Each request carries policy ID, version, status and all effective numeric values; each result echoes the exact same values in its immutable input binding. Production generation requires status=approved. Candidate/fixture-only policies may be used only with diagnostic_only=true and must remain non-production. No numeric production defaults are approved by this G1 document.

## 2. Geometry representation
Normalized boundary rings are ordered, oriented sequences of points/curve samples, with source entity references retained. Supported source CAD primitives include line, arc, polyline and supported curve entities; unsupported entities are reported. Any approximation of curves records its chord-error tolerance and source mapping.

A topological seam stores one canonical geometry sequence and endpoint node IDs. A seam is not copied into each adjacent face. Faces reference seam IDs plus external boundary-segment IDs in ordered cycles. Each face must resolve to one closed ring.

## 2.1 Native CAD provenance and exact source intervals

A normalized ring is not source-traceable merely because it stores entity handles. The request carries an immutable source entity catalogue (handle/type/layer), source span catalogue (span index, handle, part, curve kind and increasing native parameter domain), source-to-project affine transform ID and 3×3 matrix including unit conversion, and exactly one directed mapping for every normalized outer-ring/hole-ring edge. Each mapping identifies ring role/index, segment index, source span, parameter start/end, direction and measured chord error. A source span's parameter_domain is the exact selected boundary-use interval (clipped if the CAD entity is only partly selected), not necessarily the entity's full native domain. Ring segmentation preserves source-span boundaries; one normalized ring edge must not combine multiple source spans. Parameter values retain the entity's native parameterization. The source-to-project 3×3 matrix is row-major and acts on homogeneous column vectors; its linear component includes conversion to project mm.

Missing/duplicate mappings, unknown source entities/spans, collapsed/out-of-domain intervals, direction mismatch, or parameter gaps/overlaps are rejected. Each result BoundarySegment retains source_mapping_id, source span index, exact directed parameter sub-interval, transform ID and chord-error evidence. Split result segments must partition the request mapping interval exactly once. Runtime CAD adapter must reopen the immutable source asset by SHA, evaluate the original native curve and verify transformed endpoints/chord error; schema fixtures cannot prove native CAD evaluation.

## 3. Canonical entities
- Node: stable ID and one XY coordinate.
- Seam: stable ID, start/end node IDs, one canonical geometry, adjacent face IDs and provenance.
- BoundarySegment: stable ID, immutable normalized geometry, source_mapping_id, source span index, directed native parameter sub-interval, direction, transform ID and chord-error evidence.
- StoneFace: stable ID, region ID, ordered boundary uses, area and classifications.
- FaceBoundaryUse: reference kind (seam/boundary segment), reference ID and direction (+1/-1).
- Adjacency: two face IDs and exactly one shared seam ID.

An internal shared seam is referenced by exactly two adjacent faces. A boundary segment is referenced by one face and belongs to the imported region boundary. A face cannot contain duplicate references to the same physical edge. Adjacent faces traverse a shared seam in opposite directions.

## 4. Topology hard invariants
- Every face is closed; no open rings or unassigned edge fragments.
- Every internal seam has one geometry object and one stable ID.
- No duplicate or overlapping shared seam geometry.
- Junction degree is calculated from unique incident seam IDs, not duplicated per-face edge references.
- Four-way/cross junctions are forbidden.
- Every stone has at least five genuine effective edges; fake vertices cannot increase the count.
- No triangle, regular quadrilateral, sharp wedge, narrow sliver, dumbbell form or prohibited severe neck.
- Coverage, overlap, void and area conservation are independently measured.
- Outer project boundary is immutable during generation; interior seams may be optimized. Any explicit user boundary edit creates a new boundary revision and is undoable.

## 5. Precision policy
The engine must expose named values for: coordinate_snap_grid_mm, endpoint_join_tolerance_mm, curve_approximation_chord_error_mm, closure_tolerance_mm, intersection_tolerance_mm, area_conservation_tolerance_mm2, semantic_edge_angle_threshold_deg, semantic_edge_merge_window_mm and minimum_seam_length_mm. The request schema requires every effective value and the result must echo them. V2.0 does not lock all numeric values. Codex G2 must derive and test them; G1 defines the required fields, not guessed production defaults.

Do not inherit historical 0.15-degree/140-mm edge-counting settings as accepted constants without current evidence. They may be evaluated as candidate policies only. Record actual values and test sensitivity. Numeric values in the current JSON fixtures are explicitly fixture-only placeholders, not recommended or approved software defaults.

## 6. CAD export contract
- Outer outline layer: 0A-景观主线, ACI 4; export the immutable external boundary as a closed polyline per boundary ring.
- Internal seam layer: OF-填充, ACI 251.
- Number layer: 0F-铺装编号, ACI 7.
- Every physical shared seam is exported once as one independent PL/LWPOLYLINE entity. Do not emit one copy per adjacent face.
- The set of seam entities plus immutable boundary segments must form each stone's closed CAD region; all faces must be hatchable.
- Curved seams are serialized as polyline geometry (bulge or tessellated vertices) with the run's documented chord-error tolerance; no standalone ARC/SPLINE object remains on the final seam layer.
- Do not mark an individual open shared seam as a closed loop merely to satisfy a “closed PL” phrase: the closure invariant belongs to each complete stone boundary. If a project-specific CAD template requires closed flags on a different entity grouping, it must be tested without duplicating shared edges.
- All seam entities use one consistent lineweight policy (normally BYLAYER or the selected project lineweight); do not hardcode an unapproved numeric width.
- No POINT entities, zero-length segments, duplicate consecutive vertices, degenerate polyline fragments, isolated black dots, narrow double-strokes or coincident duplicate seams are permitted.
- Export must validate unique seam IDs, entity counts, no duplicates/overlaps, zero-length/degenerate entities, consistent lineweight, closure, layer names/colors and hatchability by re-importing the generated DXF.

## 7. Open technical questions
- Exact semantic-edge count policy and curve-to-edge mapping.
- Tolerance values and how they vary with drawing scale/stock size.
- DXF bulge representation versus tessellated vertices and the required chord error.
- Exact closure-bit interpretation for independent seam polylines versus closed stone face loops. Use V2.0 and real CAD round-trip tests; do not guess.


## 8. Fixture and runtime boundary
Contract CI checks region identity, exact line-parameter endpoint/geometry mapping, simple valid face polygons, union overlap, uncovered area and outside area separately (including holes), in addition to node/face identity and area. CAD native ARC/ELLIPSE/SPLINE evaluation, curve chord-error verification, effective-edge recomputation, junction/shape/curvature gates and real target-CAD hatchability are runtime evidence requirements. Preserve the owner-disposed archived nine-edge exceptions, without changing the current production classification gate. The V2.0 §6.3.1 seam-curvature rule applies across all styles; imported outline is exempt.
