# G2-13C — Four-fixture precision artifact audit

Date: 2026-12-16  
Owner: ChatGPT / Chat  
Issue: #61 · Active integration PR: #70  
Base at claim: main `3843e577`  
Branch head at claim: `3071269117c9f99fd860a749ad64a44854ff22d7`  
Status: **DIAGNOSTIC EVIDENCE PASS — NOT PRODUCTION APPROVAL**

## Scope and bounded method

Audited exactly four immutable G2-12 GitHub Actions artifact ZIPs (one each: ARC, SPLINE, bulge, hole). Downloaded once; verified each ZIP SHA-256, original input DXF SHA-256, G0 input binding, all eight inner output hashes, one generator invocation, zero return code, and non-release flags. Independently reconstructed each G1 face cycle from its ordered boundary uses; checked polygon validity/area, canonical node endpoint residual, unique two-sided seam ownership/opposite traversal, single-owner boundary segments, 5–8 genuine-edge gate, and nonadjacent seam proximity through STRtree. No generator was invoked and no G0/G1 geometry was modified.

## Immutable artifact identities

| Fixture | Actions artifact ID | ZIP SHA-256 | Original CAD SHA-256 |
|---|---:|---|---|
| ARC | 16978792263 | `87c9e8202177e42bcd8ff41f63478771127fc1300ea592b67b6666f4f40a52ad` | `c70e1f0f650975ea86ce1889e54f1e3fc47b80bfed29128f61f711940ffa8837` |
| SPLINE | 16978127969 | `4b7dae6718623b7b6ab39714cb77f78d5d0ebb0a56f50b1703d49a77802bcc92` | `1bc2532ddcec3a89d3d4721c19a4269d0458fa294f20b0c2f6f70e6e63b1db87` |
| bulge | 16979471316 | `d21b338dfa39e6e15c5a8cc473299b89c2a503acc0ee59df3a4183ad7fbd55a2` | `b32bcf447b31c89d9712c3dbb7f4492245cae195c39911d91db94163d3067b61` |
| hole | 16979546123 | `f9ec1171de90750d22dbb241a26c619c54993ae1967f0b2608745ee345a53bbd` | `7ed6b68bac0a855be42d5628d6435e1bcd0cdc748848317227728a29d100cd48` |

## Independently checked results

| Fixture | Faces | Seams | Boundary segments | Nodes | Genuine edge histogram (5/6/7/8) | Max native chord error (mm) | Max boundary node movement (mm) |
|---|---:|---:|---:|---:|---|---:|---:|
| ARC | 38 | 90 | 194 | 247 | 3 / 6 / 18 / 11 | 0.004945567 | 0.004927760 |
| SPLINE | 37 | 87 | 414 | 465 | 6 / 8 / 13 / 10 | 0.003735513 | 0.002330786 |
| bulge | 39 | 93 | 329 | 384 | 1 / 8 / 13 / 17 | 0.004945567 | 0.004626369 |
| hole | 39 | 87 | 680 | 728 | 3 / 17 / 11 / 8 | 0.004730030 | 0.002998052 |
| **Total** | **153** | **357** | **1,617** | **1,824** | **153/153 within 5–8** | **0.004945567 max** | **0.004927760 max** |

Additional findings:
- All four source CAD hashes matched both the G1 request binding and G0 geometry input binding.
- Every G0 generator ran exactly once; all four G0 local results were PASS.
- Canonical seam endpoint residual: **0 mm** in all four cases.
- Each seam has exactly two opposite-direction face references; each external boundary segment has exactly one face owner.
- All reconstructed face cycles are closed and valid; stored face areas match reconstructed polygons within (10^{-7}) mm².
- No nonadjacent seam pairs within 0.001 mm probe (and therefore none at the narrower 0.0001/0.00001/0.000001 mm probes).
- No four-way or near-four-way junctions in the four fixed results.
- All result QA fields remain NOT VERIFIED; diagnostic run is not production release.

## Nine tolerance decisions — no self-approval

| Field | Candidate value | G2-13C disposition |
|---|---:|---|
| coordinate_snap_grid_mm | 0.000001 | NOT EXERCISED as a global production snap; canonical topology uses exact node identity. Semantics/scale policy unresolved. |
| endpoint_join_tolerance_mm | 0.0000001 | Fixed fixture endpoint evidence only; no arbitrary CAD/runtime join envelope. |
| curve_approximation_chord_error_mm | 0.01 | Four original native CAD fixtures measured below 0.005 mm; supports candidate margin, not universal approval. |
| closure_tolerance_mm | 0.000001 | Fixed result cycles close; production-scale accumulated error budget unresolved. |
| intersection_tolerance_mm | 0.000001 | No near nonadjacent pairs in fixed networks; arbitrary CAD sensitivity unresolved. |
| area_conservation_tolerance_mm2 | 0.00001 | Fixed fixture area checks pass; general production accumulation bound unresolved. |
| semantic_edge_angle_threshold_deg | 0.15 | Existing full-factorial evidence remains fixed-sample candidate only. |
| semantic_edge_merge_window_mm | 140 | Existing full-factorial evidence remains fixed-sample candidate only. |
| minimum_seam_length_mm | 0.01 | Numerical degeneracy floor only; not the visual short-seam rule. |

**Decision:** all nine remain `candidate_not_approved`. No production request may use these as approved defaults. In particular, do not interpret the 0.005 mm observed chord maximum as permission to silently change the 0.01 mm candidate or to approve it for arbitrary CAD.

## Remaining G2 blockers (not solved by this audit)

1. Exact original input CAD/run provenance for `A-120m2-seed23` (16,766 × 7,153 mm generated output) remains NOT RECOVERED. The 12,000 × 10,000 mm and 15,000 × 8,000 mm M9-07 rectangles are different inputs and are not substitutes.
2. No real supplier-issued stock specification is present: supplier identity, stock L/W/H, finished thickness, kerf, trim/processing allowance, usable dimensions and cutting directions remain missing.
3. No production-approved nine-value tolerance policy exists.
4. The current G0→G1 worker is a bounded four-fixture diagnostic, not a general production CAD asset resolver/runtime.
5. Design/fabrication/delivery QA and product visual/use acceptance remain NOT VERIFIED.

## Reproduction

Use Python 3.12 with the repository's pinned Shapely 2.1.2. Download the four Actions artifacts by the IDs above into `development/records/G2-CHATGPT/G2-13C-ARTIFACTS/`, then run:

```bash
python research/g2_chatgpt/precision_artifact_audit.py --artifacts-dir development/records/G2-CHATGPT/G2-13C-ARTIFACTS --json-out /tmp/G2-13C-audit.json
python -m unittest research.g2_chatgpt.test_precision_artifact_audit -v
```

The Actions artifact downloads are temporary and are not represented as durable repository assets. The audit script embeds the exact artifact IDs and SHA-256 identities and fails closed if the downloaded bytes differ. Do not mistake an artifact name or expired Actions link for a permanent repository copy.

## Next operation

Continue G2-13D: conduct a focused provenance/source archive inventory only for the exact seed23 original CAD and same-run manifest, then close the vendor-specification evidence inventory by classifying existing project records versus genuinely supplier-issued documents. No tolerance approval, no new generator run, no seed scan, no ABCDE rerun, no G3 implementation.
