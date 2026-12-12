# Development checkpoint

- Canonical repository: `ecopoxileher62-ctrl/Natural-Stone-Studio`
- Last candidate audited: `0.8.5-dev`
- 0.8.5 source archive SHA-256: `af1dd0e3ac98b36402b561e92de7358c3d86ae9bcdfaf0c5a1fa55529ed4d1b1`
- Source archive integrity: 217 ZIP entries, CRC passed; 216/216 manifest entries and SHA-256/size checks passed.
- The repository currently contains governance/audit documents only. The full application source tree has **not** yet been imported; do not claim code fixes are committed until import is complete.

## Visual and generator status
- **User rejection (2026-12-12):** the new 0.8.5-dev paving output is visually worse than the previous A/B frozen result and does not meet acceptance.
- 0.8.5's global dual-graph output is a geometry-only experiment. The benchmark records visual status `NOT_ACCEPTED` and reference similarity `null`. It must not replace the A/B generator or be presented as an A/B candidate.
- Preserve A and B as separate immutable visual baselines. Do not mix styles.
- Approved A original SHA-256: `e3b1ce08d19577bde1c3191cf3148ec1bba0d825c20dbdd7fefa667c17736f32`.
- Approved B original SHA-256: `5a900728e55d981626422f03b34c6a27037db29f9d5cad369227a4ca6ef45113`.
- Only the user's original images or images explicitly approved by the user may be used. No generated substitute images and no web/network images.

## Audit evidence
- `GENERATOR-REGRESSION-AUDIT-2026-12-12.md` records the confirmed route/approval defects and fix order.
- GitHub issue #1 tracks the P0 fix: restore A/B reference-guided generator routing and enforce approved-reference gating.
- 0.8.5 focused regression: 18 passed, including A/B baseline fixture and global optimizer/portfolio tests.
- Full A/B 120 m² run exceeded the 300-second audit window; it is **unverified**, not passed.
- Prior 0.6.93 semantic-edge metric change altered A/B candidate ranking and node moves; 0.6.94 restored historical A/B ranking via `semantic_edges=False`. Preserve this regression guard.

## Mandatory next steps
1. Import the full 0.8.5 source tree and assets into this repository; verify all paths and hashes.
2. Freeze production A/B route on `visual_baseline.generate`; keep global dual optimizer experimental/opt-in.
3. Route A/B by approved original-image SHA-256 identity, not display/style ID.
4. Enforce explicit approval for all custom image and saved-preset generation paths.
5. Make any alternative optimizer reference-aware during generation and candidate ranking: morphology, orientation, adjacency, neighbor-degree and seam rhythm. Geometry-only success cannot pass visual acceptance.
6. Run A and B separately on 120 m², fixed boundary/seeds, with only the corresponding original image. Require geometry gates plus human visual acceptance.
7. Only then consider a production baseline update.

Future work must branch from the latest canonical main, commit tests/evidence with each source change, and merge reviewed work before other environments sync.
