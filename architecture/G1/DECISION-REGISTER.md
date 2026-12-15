# G1 Decision and Risk Register
| ID | Topic | Current contract | Status / owner |
|---|---|---|---|
| D01 | App/engine separation | Versioned engine port; no UI imports engine internals | G1 architectural decision |
| D02 | Engine runtime | Local worker process behind replaceable adapter; NDJSON stdio proposal | Proposed; verify G6 stability |
| D03 | Units/frame | mm, project-local XY, explicit source transform | Fixed |
| D04 | Topology | One canonical shared Seam ID referenced by both adjacent faces | Fixed hard invariant |
| D05 | Geometry precision | IEEE-754 double compute; decimal round-trip serialization; versioned tolerance policy | Proposed; G2/G3 test |
| D06 | Fabrication input | Multi-stock/process constraints enter generation request | Fixed by V2.0 |
| D07 | Fabrication checks | 2D piece fit, thickness/3D cut, whole-batch nesting separate | Fixed by V2.0 |
| D08 | QA | Design, fabrication and construction delivery gates independent | Fixed |
| D09 | Style binding | One immutable original image SHA/profile version per run by default | Fixed |
| D10 | P/M/S | V2.0 retains 35/50/15 target and accepted ranges; current visual iteration uses style_priority (ratios reported/advisory) until owner reactivates enforce_targets; preserve selected-reference size/adjacency rhythm and do not distort shapes to force ratios | Product capability fixed; current iteration mode owner-directed 2026-12-09/14 |
| D11 | W semantics | W special numbering class; interaction with P/M/S and area denominator unresolved | Open; must not exclude area silently |
| D12 | Effective edges | ≥5 genuine edges; exact angle/merge/curve policy unresolved | Codex G2 evidence + technical review |
| D13 | Other shape thresholds | acute angle, neck, aspect ratio, curvature, long-seam thresholds | Open; evidence-backed G2/G3 |
| D14 | Visual target | Recent owner direction 80–90%; V2.0 text says 70–80% | Controlled spec amendment required |
| D15 | DWG | Adapter boundary only; converter product/licensing/deployment undecided | No paid choice without owner approval |
| D16 | DXF seam entity | One independent PL per shared seam; closed stone regions; arc-to-PL tolerance and closure-bit details need exact fixture agreement | Export contract must preserve single-object topology |
| D17 | Detail grouping | Same contour within approved tolerance AND same fabrication signature | Fixed by V2.0 |
| D18 | Project persistence | Versioned project folder/package, immutable assets, command journal, atomic snapshots | G1 design; implementation later |
| D19 | Numbering | P/M/S/W, unique stable IDs; separate detail IDs; reduced display digits | V2.0; exact digit/overflow rule requires controlled policy |
| D20 | Phase ownership | Codex is primary lead for G0/G2/G3 and later core integration; ChatGPT owns G1 architecture/contracts; WorkBuddy is Codex's supporting execution endpoint for bounded non-overlapping tasks | Owner-directed allocation, 2026-12-14 |
| D21 | Codex quota protection | Reserve scarce Codex quota for visual-critical computation, core algorithm/geometry implementation and decisive technical review; delegate routine docs, fixtures, mechanical checks, regression execution, adapters, packaging and evidence gathering to WorkBuddy/scripts | Owner-directed allocation; no paid upgrade without consent |
| D22 | API envelope/payload separation | Common transport envelopes are separate from operation payload schemas; accepted, non-terminal event, completed-result and failed/cancelled error messages have distinct schemas. Generate payload is separately validated. | G1 contract decision; Codex review pending |
| D23 | Tolerance policy provenance | Every request carries policy ID/version/status and all effective numeric values; result echoes them. Production requires approved policy; candidate/fixture-only is diagnostic-only. | Contract fixed; numeric values Codex G2 must derive |
| D24 | Result semantic validation | Result must resolve endpoint nodes, close every face cycle, traverse shared seams oppositely, map exactly one adjacency per seam, conserve per-face/region area and reconcile P/M/S summaries. | G1 contract; runtime engine proof pending |
| D25 | Non-generation operation payload schemas | All 11 non-generation operations have explicit request/result payload definitions in operation-payloads.schema.json, with 22 positive and 22 negative fixtures; validator checks each direction. Future operations must extend the registry before implementation. | Schema/fixture CI PASS; Codex semantic review and runtime NOT VERIFIED |

## Risks and controls
- 0.8.6-dev is recovered audit material, not an approved active source baseline.
- Historical reports using superseded A/B cannot prove current A-r2/B-r2 style acceptance.
- G0 is PASS (PR #58/#59); G1 architecture accepted upon PR #60 integration. Actual product baseline and runtime remain separate.
- G2 must deliver mathematical evidence and candidate route decision; G3 must implement that approved route rather than reopen unbounded algorithm search.
- No vendor stock specification is approved; fabrication PASS cannot be assumed.
- Current visual target discrepancy must be handled through a controlled V2.0 update, not by quietly changing machine metrics.


| D26 | Reusable style library | User-level library stores immutable original image assets and versioned reusable StyleProfiles; project runs pin an exact profile/image snapshot. In-use profile versions are not destructively deleted. | G1 design; implementation G6 |
| D27 | Current grade-control mode | style_priority reports P/M/S ratios but does not enforce quotas in the current visual iteration; enforce_targets activates V2.0 targets. | Owner-directed current iteration policy; future mode remains available |

| D28 | DXF clean-line serialization | One independent shared-seam PL/LWPOLYLINE per physical seam; no duplicate, zero-length, isolated POINT/dot, degenerate fragment or narrow double-stroke; uniform lineweight policy; closed face loops must hatch after re-import. | G1 export contract; target-CAD round-trip pending |


| D29 | Native CAD provenance | Every normalized ring edge maps to immutable source asset/entity/span/part, directed native parameter interval and transform; result BoundarySegments retain mapping ID and sub-interval | G1 contract decision |
| D30 | Request digest | RFC 8785 JCS over full request envelope excluding only request_sha256; SHA-256; digest includes request ID, operation and payload | G1 transport decision |
| D31 | Receiver binding | Recompute against immutable registered request; compare project/revisions/boundary SHA/transform/style/seed/tolerance fields | G1 transport decision |
| D32 | G0 dependency | G0 PASS per merged PR #58 and closure evidence 11/11 | 2026-12-15 status update |


| D33 | Async terminal and CAD validation | Same native mapping for validate_boundary and generate; registered job_id required after ack; independent overlap/void/outside checks | G1 contract |
| D34 | Seed recovery | Requested/effective seeds, ordered attempts and versioned recovery policy; first passing attempt only | G0-aligned contract |
| D35 | Review and release | Authorized same-endpoint review, CI 49515298081, formal gate record; #61 G2 and #62 APP-01 | G1 final acceptance |
