# G2-13A — four-fixture precision evidence cross-check

Date: 2026-12-16  
Owner: ChatGPT / Chat  
Source: final G2-12 CI Run #49756121762, commit `e6690c8f564fd48961105bf8815ac60fbdbf4487`  
Status: **READ-ONLY EVIDENCE AUDIT COMPLETE; ALL NINE TOLERANCES REMAIN CANDIDATE / NOT APPROVED.**

## Scope

Independently inspected the exact ARC, SPLINE, bulge and hole artifacts from the final four-fixture diagnostic CI. Recomputed every G1 seam polyline length and every seam/boundary endpoint-to-canonical-node residual from the result geometry. Independently counted per-face `genuine_effective_edge_count`. Native chord error and boundary-node displacement were read from the hash-bound run manifests. No generator was invoked and no geometry was modified.

## Results

| Fixture | Faces | 5–8 genuine edges | Min complete shared seam | Max native chord error | Max boundary-node move | G0 area error | Four/near-four |
|---|---:|---:|---:|---:|---:|---:|---:|
| ARC | 38 | 38/38 | 183.423 mm | 0.004946 mm | 0.004928 mm | 0 | 0/0 |
| SPLINE | 37 | 37/37 | 183.637 mm | 0.003736 mm | 0.002331 mm | 0 | 0/0 |
| bulge | 39 | 39/39 | 183.748 mm | 0.004946 mm | 0.004626 mm | 0 | 0/0 |
| hole | 39 | 39/39 | 183.034 mm | 0.004730 mm | 0.002998 mm | 0 | 0/0 |

Across 153 faces, no face fell outside 5–8 genuine effective edges. All canonical seam/boundary endpoint residuals were exactly 0.0 mm. Maximum native chord error and maximum boundary-node displacement were both below 0.005 mm. All four G0 reports recorded zero four-way/near-four-way junctions and zero area error. The largest reported overlap is (9.31\times10^{-10}\,\mathrm{mm}^2), within the existing local numerical report.

The smallest complete shared seam was 183.034 mm; the candidate 0.01 mm minimum-seam value is therefore only a numerical degeneracy floor, not a visual short-line criterion.

## Nine candidate tolerances — evidence status

- `coordinate_snap_grid_mm = 1e-6`: not exercised by these results; canonical topology uses node identity, not global snapping.
- `endpoint_join_tolerance_mm = 1e-7`: native endpoint/vertex residuals were 0–3.38e-12 mm; result node endpoint residuals exactly 0.
- `curve_approximation_chord_error_mm = 0.01`: four native maxima 0.003736–0.004946 mm; source-only request sampling target is 0.005 mm.
- `closure_tolerance_mm = 1e-6`: zero G0 wall drift and exact G1 canonical endpoint references in these fixtures.
- `intersection_tolerance_mm = 1e-6`: zero four-way/near-four-way junctions; the complete nonadjacent-edge distance sensitivity test was not rerun as part of this audit.
- `area_conservation_tolerance_mm2 = 1e-5`: zero G0 area error and G1 area semantics passed; not a universal production-scale accumulation proof.
- `semantic_edge_angle_threshold_deg = 0.15` and `semantic_edge_merge_window_mm = 140`: all 153 faces classified 5–8 in these four outputs; fixed samples do not prove universal optimality.
- `minimum_seam_length_mm = 0.01`: observed minimum complete seam 183.034 mm; no degenerate seam in these fixtures.

The machine-readable detail is in `G2-13A-FOUR-FIXTURE-PRECISION-AUDIT.json`, including exact artifact IDs and ZIP SHA-256 values.

## Decision

This is additional evidence, not a production policy approval. All nine values remain `candidate_not_approved`. Approval must come from the designated engineering/product authority after review of the full scope, error budget, risk and production operating envelope. The audit does not infer or create that approval.

Overall G2 remains NOT VERIFIED; G3 remains BLOCKED. Separate blockers also remain: A-120m2-seed23 original CAD provenance is NOT RECOVERED, and real vendor stock/height/usable-dimension evidence is missing.
