# Generator Regression Audit — 2026-12-12

**Status:** source/report audit complete; production source fix pending source import.  
**Severity:** P0 visual-generation route regression.  
**Issue:** #1 — Restore A/B reference-guided generator route and enforce approved-reference gate.

## 1. User's binding image-source rule

Only the user's original reference images or images the user has explicitly approved may be used for reference, comparison, or acceptance. No generated substitutes, no web/network images, and no inferred replacement references. A and B remain separate; one generation uses one reference only.

## 2. Audit inputs and integrity

- Source: `NSS-0.8.5-dev-full-source.zip`
- Archive SHA-256: `af1dd0e3ac98b36402b561e92de7358c3d86ae9bcdfaf0c5a1fa55529ed4d1b1`
- ZIP: 217 entries; CRC check passed.
- `SOURCE-MANIFEST-0.8.5.json`: 216/216 files present; every listed size and SHA-256 matched.
- A original SHA-256: `e3b1ce08d19577bde1c3191cf3148ec1bba0d825c20dbdd7fefa667c17736f32`
- B original SHA-256: `5a900728e55d981626422f03b34c6a27037db29f9d5cad369227a4ca6ef45113`
- A/B original bytes match across the recovered A/B checkpoint, 0.8.3 source and 0.8.5 source.
- 0.8.5 focused regression: **18 passed** (A/B baseline fixture, global dual optimizer, candidate portfolio).
- A/B formal 120 m² execution exceeded the 300-second execution window in this audit. It is **unverified**, not passed.

## 3. Confirmed generator findings

### P0-1. The 0.8.5 preview used a geometry-only experimental optimizer, not the A/B generator

The recorded benchmark calls `optimize_global_dual_partition(boundary, cfg, target_count=220, iterations=45000, seed=20261214)`. That optimizer assigns triangulated scaffold faces to connected regions and optimizes stock/aspect/semantic-edge/topology costs. It does not receive the A/B reference image, approved profile, reference seam network, or reference-adjacency constraints. Its output is a union of scaffold faces; it does not run the A/B seam-shaping recipe.

The benchmark records 189 stones, 568 shared seams, geometry hard gates passing on one rectangle, but:
- visual assessment: `NOT_ACCEPTED`;
- reference similarity: `null`;
- visual description: predominantly straight-edged/mechanical.

Therefore this is not an A/B visual candidate and cannot replace the A/B baseline.

### P0-2. Candidate ranking ignores visual/reference similarity

`core/candidate_portfolio.py::candidate_hard_gate_key` ranks stock, topology, coverage, overlap, aspect, semantic edges, junction valence and connectedness. It does not rank reference morphology, adjacency, orientation, or seam rhythm. A geometrically clean but visually unrelated candidate can rank first.

### P0-3. A/B route dispatch depends on both style ID and image bytes

`__main__._generate` enters `visual_baseline.generate` only when the style ID is a built-in A/B ID and the image bytes exactly match that built-in image. The same approved A/B original imported under a custom style ID can fall through to `generate_reference_candidate`, changing the generation algorithm and adjacency.

Fix dispatch by immutable approved-reference SHA-256 identity, not a mutable filename/display/style ID. Keep A and B bound to separate generation profiles.

### P0-4. Custom reference approval is not enforced on every generation path

`ReferenceLibrary.bind_for_generation` correctly rejects unapproved profiles by default. But CLI `--image` directly analyzes an image and creates a preset; `--preset` loads a preset directly. These paths do not pass through the approval binding gate.

Every custom reference must be blocked until explicit user approval. Only the two confirmed A/B original hashes may be admitted through a dedicated immutable allowlist.

### P1-1. A previous A/B ranking regression must remain protected

0.6.93 allowed the new semantic-edge metric to alter archived A/B candidate ranking and post-processing node choices. 0.6.94 restored historical visual ranking (`semantic_edges=False`) while retaining independent geometry-derived semantic-edge hard gates. The current 0.8.5 A/B fixed-fixture test passes; this adapter must not be removed or silently unified.

## 4. Required fix order

1. **Freeze production route:** A/B production generation stays on `visual_baseline.generate`. Keep `global_dual_optimizer` opt-in and geometry-experimental; never use it as an A/B replacement.
2. **Fix reference dispatch:** exact approved A/B image hashes must route to their corresponding A/B path even if the display/style ID changes.
3. **Enforce approval:** all custom image and saved-preset routes must pass one approval binding. Reject unapproved images/profiles. No silent fallback.
4. **Fix portfolio selection:** reference-guided optimization must include reference-derived shape distribution, orientation, adjacency/neighbor-degree and seam-rhythm constraints during generation and ranking. Geometry-only scores cannot pass visual acceptance.
5. **Add regression tests:** same A/B original bytes under built-in/custom IDs choose the same A/B route; unapproved images are rejected; A/B fixed digests stay stable; adjacency/seam metrics cannot regress; geometry hard gates remain non-compensatory.
6. **Formal retest:** A and B separately, fixed 120 m² boundary and seeds, original images only, full layout, close-ups, geometry report and human visual decision. Any timeout remains unverified.

## 5. Audit boundary

No production source code was changed in this audit. No new or web-sourced reference imagery was created or used. The existing 0.8.5 preview remains visually rejected. The GitHub repository still requires the full source tree import before source fixes can be committed here.
