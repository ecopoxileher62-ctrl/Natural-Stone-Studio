# MIG-001 Binary Integrity Audit — Round 1

Date: 2026-12-12
Status: PARTIAL PASS — selected files materialized, hashed, and ZIP integrity-tested. This is not a baseline selection or full migration.

## Independently materialized artifacts

| Artifact | Bytes | SHA-256 | ZIP test |
|---|---:|---|---|
| NSS-development-checkpoint-0.6.15.zip | 3,904,567 | `f96c71c70f630d8960fb680146b91545d9748f26d9865724229dc5cc7fa099de` | PASS; 73 entries |
| NSS-development-checkpoint-0.6.16-experimental.zip | 5,212,295 | `5795a0d0ebf75e74ce5fa68d1ffc28c46a129f95d1184e093529ba137350c341` | PASS; 121 entries |
| Natural-Stone-Studio-Codex-Handoff-20261208.zip | 279,512,487 | `5bfc5a6512542238fbe356b0ebf293cc8803e05e3d44deb2210170b3e0628c2c` | PASS; 337 entries |
| natural_stone_studio_m9_07_stage4.zip | 42,123,367 | `0ddc888f790dc851a914b8042ecf9d23f40cdf308150c8bfb305de86ddba6b69` | PASS; 167 entries |
| NSS-production-work-in-progress.zip | 1,297,767 | `1c821aaf2162c230594903f7519ab1c1e7365b4f2dfd8e9132d3ed198b8b7f56` | PASS; 54 entries |
| NSS-stock-fit.patch | 8,904 | `a8ce7ab9911f49de71135d82a741cb1461e3d21b669befa348b6500f3fff0d8f` | N/A |

ZIP PASS means Python ZipFile.testzip() returned no corrupt member for the complete archive.

## Critical A/B original-image verification

The 0.6.15 archive contains:
- `natural_stone_studio/default_styles/REF-A-original.webp`, 270,678 bytes, SHA-256 `e3b1ce08d19577bde1c3191cf3148ec1bba0d825c20dbdd7fefa667c17736f32`.
- `natural_stone_studio/default_styles/REF-B-original.webp`, 277,092 bytes, SHA-256 `5a900728e55d981626422f03b34c6a27037db29f9d5cad369227a4ca6ef45113`.

Both hashes exactly match the approved A/B reference hashes previously recorded in project handoff materials. The same two exact hashes also appear in the 0.6.16 experimental archive (both the source tree and build/lib copy). This verifies that the approved A/B byte-identities are present inside these two checkpoint archives. It does not yet prove which Library standalone image uploads correspond to A/B, nor authorize replacing the original uploads.

## Findings

1. 0.6.15 ZIP is structurally readable and contains 73 entries, a source manifest, package wheel, application source, tests/packaging assets, and the A/B original images.
2. 0.6.16 experimental ZIP is structurally readable and contains 121 entries, a 0.6.16 manifest, stock-fit experiment note, build/lib copy, and expanded core modules.
3. The 279 MB Codex Handoff archive is structurally readable and contains 337 entries, including a project overview, mathematics/algorithm documents, original documents, DOC/DOCX and TXT historical records. It is a substantial historical record package, not just a binary checkpoint.
4. M9-07 Stage 4, production WIP, and stock-fit patch are readable and hash-identified.
5. The second Library copy `NSS-development-checkpoint-0.6.16-experimental(1).zip` could not be materialized through the current Library path in this round. Its duplicate identity remains NOT VERIFIED.
6. M9-07 Stage 3 archive also could not be materialized through the current Library path in this round. Its hash and ZIP integrity remain NOT VERIFIED.
7. No candidate has been promoted as authoritative. File presence, ZIP integrity, and image hash matches do not establish visual acceptance or software production readiness.

## Next steps

- Materialize and hash the second 0.6.16 archive and Stage 3 archive via an authorized route.
- Compare 0.6.15 and 0.6.16 source manifests file-by-file and inspect build/lib duplication.
- Extract the Codex Handoff's complete docs/history inventory; preserve originals and provenance.
- Compare later checkpoints/wheels and reconcile the repository README's 0.8.5-dev note against available 0.8.2/0.8.3 wheels.
- Perform build and tests only in isolated audit copies.
- Submit a baseline recommendation for owner approval; do not merge source into main before approval.
