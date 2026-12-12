# ABCDE Original Reference Image Register

Purpose: immutable source register for the five user-approved style references. Every generated task selects exactly one style ID. This register records original bytes and provenance; it does not claim the style-learning engine or 120 m² visual acceptance is complete.

## Binding rules
- Only exact user-uploaded originals or images explicitly approved by the user may be used.
- No AI-generated, web-searched, stock, redrawn, cropped, or recompressed substitute may replace an original.
- Preserve original filenames and bytes. Analysis derivatives must be stored separately and linked to the original SHA-256.
- One generation task binds one style ID only. A/B/C/D/E profiles remain independent.
- Compare the software's real output against the corresponding unmodified original; display-only proportional scaling is allowed, cropping or repainting is not.

## A/B — approved reference identities

Source archive: `NSS-development-checkpoint-0.6.15.zip` in the Library, 3,904,567 bytes, SHA-256 `f96c71c70f630d8960fb680146b91545d9748f26d9865724229dc5cc7fa099de`. ZIP integrity check passed. The exact embedded image bytes match the approved A/B hashes recorded in M9-07 project evidence.

| Style | Canonical filename | Dimensions | Bytes | SHA-256 | Status |
|---|---|---:|---:|---|---|
| A | `REF-A-original.webp` | 1600 × 711 | 270,678 | `e3b1ce08d19577bde1c3191cf3148ec1bba0d825c20dbdd7fefa667c17736f32` | Exact bytes verified in 0.6.15 archive; standalone upload-location provenance pending |
| B | `REF-B-original.webp` | 1600 × 1600 | 277,092 | `5a900728e55d981626422f03b34c6a27037db29f9d5cad227a4ca6ef45113` | Exact bytes verified in 0.6.15 archive; standalone upload-location provenance pending |

A/B source-byte verification is distinct from visual acceptance. Neither A nor B is currently approved as a passing 0.8.6 visual result.

## C/D/E — original user-upload assets independently recovered

Canonical Library package:
`/碎拼软件开发/04_意向图资产/CDE原始意向图/NSS_CDE_original_reference_assets.zip`

- Package size: 137,468 bytes
- Package SHA-256: `5685cd06551b6bf1d446dbc05e4ae58a47a2392134ee13aea4c890cc01bb3054`
- ZIP integrity: PASS (`testzip() = None`)
- Package manifest explicitly maps the three exact user uploads to C/D/E and records `original_user_upload_verified`.

| Style | Canonical filename | Runtime upload filename in manifest | Dimensions | Bytes | SHA-256 | Status |
|---|---|---|---:|---:|---|---|
| C | `C_原始意向图_上传顺序1.webp` | `image(2).webp` | 948 × 1659 | 59,910 | `e607ef4d808c23c718406b4f0734dcc535017682fd0236b471eaa90053acb36a` | Original bytes recovered and verified |
| D | `D_原始意向图_上传顺序2.webp` | `image(3).webp` | 1278 × 1231 | 44,994 | `e7180d26d502be9165b1ce3d9ec0047bac7e2c33a77ebd558a32d23d49cfe08f` | Original bytes recovered and verified |
| E | `E_原始意向图_上传顺序3.webp` | `image(4).webp` | 2048 × 704 | 32,000 | `d14fd9e4195789f666cbdc5d8de8eddc013a31ec7ad9a33095c6626a85b215ef` | Original bytes recovered and verified |

Important filename distinction: the canonical C/D/E originals are the files inside the package above. Other files with similar names in `04_意向图与风格资产/用户上传原始图_待身份核验/` are separate uploads and must not be substituted based on basename alone. Always compare exact SHA-256.

## GitHub migration state

- A/B/C/D/E original bytes are now identified and hash-verified from the Library/checkpoint sources listed above.
- The five binary image files have **not yet been committed to GitHub**. The GitHub repository currently contains this register only; binary migration is a G0 task.
- Do not claim the repository's five-image binary asset set is complete until all five original bytes are committed and re-hashed from a clean Git clone.

## Visual acceptance protocol

For each style independently:
1. Bind one style ID and exact original SHA-256.
2. Record source package/file, CAD boundary, 120 m² area, seed, generator version, profile version and parameters.
3. Display the unmodified original beside the software's actual generated result.
4. Evaluate shape distribution, effective edges, convex/concave complementarity, adjacency/meshing, seam rhythm, directionality, size rhythm and boundary adaptation.
5. The 70–80% target is a human visual acceptance decision; machine metrics are diagnostic only.
6. Record geometry, fabrication, topology and drawing-output gates separately from visual acceptance.

## Remaining work

Image identity and original-byte recovery do not prove automatic vectorization, style-model training, generation integration, cross-boundary generalization or 120 m² visual acceptance. Those remain development and acceptance tasks under G2–G4.
