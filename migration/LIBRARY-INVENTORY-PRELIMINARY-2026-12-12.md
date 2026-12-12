# MIG-001 Preliminary Library Inventory Report

Date: 2026-12-12
Scope: ChatGPT Library path `/碎拼软件开发/`
Status: PARTIAL — discovery only; no binary archives extracted or hashed in this pass.

## Verified discovery facts

- Recursive Library listing returned 200 entries on the first page and 200 entries on the next page; pagination continued, so this is a lower bound, not a complete inventory count.
- The project Library contains distinct folders for control files, formal source/recovery, checkpoints, specifications, reference assets, handoffs, tests, history, releases, tools, and three-endpoint integration.
- The inventory contains multiple duplicate-location artifacts (same filenames and sizes in root and subfolders). These must be hash-compared before deduplication.
- User-uploaded image files are present in `04_意向图与风格资产/用户上传原始图_待身份核验/`; their names alone do not establish A/B identity.
- A/B and C/D derived/reference assets are stored in separate paths. Do not treat derived visual previews as original references.

## Important source/version assets observed

| Asset | Library size (bytes) | Current interpretation |
|---|---:|---|
| `NSS-development-checkpoint-0.6.15.zip` | 3,904,567 | Historical checkpoint; not yet audited |
| `NSS-development-checkpoint-0.6.16-experimental.zip` | 5,212,295 | Experimental candidate |
| `NSS-development-checkpoint-0.6.16-experimental(1).zip` | 5,212,295 | Duplicate-size candidate; byte identity NOT VERIFIED |
| `Natural-Stone-Studio-Codex-Handoff-20261208.zip` | 279,512,487 | Large handoff package; not yet extracted or audited |
| `natural_stone_studio_m9_07_stage3_reference_learning_v3.zip` | 33,025,687 | Stage 3 candidate |
| `natural_stone_studio_m9_07_stage4.zip` | 42,123,367 | Stage 4 candidate |
| `NSS-production-work-in-progress.zip` | 1,297,767 | WIP candidate |
| `NSS-stock-fit.patch` | 8,904 | Patch candidate |
| `natural_stone_studio-0.6.15-py3-none-any.whl` | 1,300,895 | Wheel artifact |
| `natural_stone_studio-0.6.18-py3-none-any.whl` | 1,315,956 | Later wheel artifact |
| `natural_stone_studio-0.6.59-py3-none-any.whl` | 1,332,086 | Later wheel artifact |
| `natural_stone_studio-0.8.2.dev0-py3-none-any.whl` | 1,377,739 | Development wheel |
| `natural_stone_studio-0.8.3.dev0-py3-none-any.whl` | 1,378,282 | Development wheel |

The existing GitHub README reports `0.8.5-dev` as a candidate, while this Library listing visibly contains wheel artifacts through `0.8.3.dev0`. This is a provenance/version discrepancy to investigate, not evidence that either version is the current complete source.

## Additional development evidence observed

- M9-07 Stage 1 and Stage 3 reports and reference-analysis JSON.
- SIZE-01 Stage 1 density/local-reallocation report, Stage 2 node-move evidence, Stage 3 split-feasibility report, Stage 4 isolated prototype report, Stage 5 optimizer prototypes, and Stage 6 merge prototype.
- A/B shared-span update, light-joint import update, reference-A contour update, uniform-sizing and validation patches.
- Visual previews for A/B, M9-07, junctions, seams, CAD boundaries, and Ningbo paving reviews.
- Historical wheels from 0.6.2 through 0.6.59 were visible across the first two listing pages, with gaps and duplicate copies.

## Approved reference hashes recorded in prior project handoff (bytes still need verification)

- A: `e3b1ce08d19577bde1c3191cf3148ec1bba0d825c20dbdd7fefa667c17736f32`
- B: `5a900728e55d981626422f03b34c6a27037db29f9d5cad369227a4ca6ef45113`

These hashes are recorded as targets only. No original image bytes were hashed in this inventory pass.

## Next required steps

1. Continue every Library pagination cursor until exhausted; produce a full path/size/type inventory.
2. Materialize the candidate archives and compute SHA-256 without modifying originals.
3. Inspect ZIP manifests, package metadata, source trees, tests, build scripts, and embedded commit/version identifiers.
4. Compare duplicate archives with identical names/sizes by actual hashes.
5. Compare all source candidates and patches by ancestry and content, not filename chronology.
6. Recover the approved A/B original image bytes and verify the hashes above.
7. Only then propose one authoritative baseline for owner approval.

## Integrity and limitations

- This report is a partial inventory, not a full migration.
- No Library file was modified or deleted.
- No source archive was merged into GitHub.
- No original image was renamed or replaced.
- No SHA-256 of archive or image bytes was calculated in this pass.
- No source baseline was promoted.


## Additional exact reference asset recovery — 2026-12-12

The earlier preliminary inventory did not include the separate top-level folder `/碎拼软件开发/04_意向图资产/`. A targeted listing found:
- `CDE原始意向图/NSS_CDE_original_reference_assets.zip` — 137,468 bytes; SHA-256 `5685cd06551b6bf1d446dbc05e4ae58a47a2392134ee13aea4c890cc01bb3054`; ZIP integrity PASS.
- `CDE风格学习/C_STYLE_REFERENCE.webp` — 59,910 bytes; `D_STYLE_REFERENCE.webp` — 44,994 bytes; `E_STYLE_REFERENCE.webp` — 32,000 bytes; plus style profiles and learning documentation.
- The canonical package contains C/D/E exact original upload files and ASSET_MANIFEST. Dimensions and individual SHA-256 values are recorded in `references/ABCDE-ORIGINAL-IMAGE-REGISTER.md`.
- A/B exact bytes were extracted from `02_开发检查点/NSS-development-checkpoint-0.6.15.zip` and matched the approved hashes.
- This corrects the earlier assumption that C/D/E raw originals were not recoverable. The five image binaries are still not committed to GitHub.
- Exact 0.8.6-dev source ZIP and wheel were not found in the inspected Library folders; G0 requires recovery from the original development workspace or owner upload.
