# ABCDE Original Reference Image Register

Purpose: canonical register for the five exact user-provided original style images. This register distinguishes original-image identity from style-learning completion and visual acceptance.

## Binding rules
- Only exact user-uploaded originals or images explicitly approved by the user may be used.
- No AI-generated, web-searched, stock, redrawn, cropped, or recompressed substitute may replace an original.
- Preserve original filenames and bytes. Analysis derivatives must be stored separately and linked to the original SHA-256.
- One generation task binds one style ID only. A/B/C/D/E profiles remain independent; no implicit style blending.
- Compare actual software output against the corresponding unmodified original. Display-only proportional scaling is allowed; cropping or repainting is not.
- V2.0 is the highest product authority. Image registration does not prove the style-learning engine or generator is complete.

## A/B — approved reference identities

Source archive: `/碎拼软件开发/02_开发检查点/NSS-development-checkpoint-0.6.15.zip`
- Size: 3,904,567 bytes
- SHA-256: `f96c71c70f630d8960fb680146b91545d9748f26d9865724229dc5cc7fa099de`
- ZIP integrity: PASS
- The exact embedded image bytes match the approved A/B hashes recorded in M9-07 project evidence.

| Style | Canonical filename | Dimensions | Bytes | SHA-256 | Status |
|---|---|---:|---:|---|---|
| A | `REF-A-original.webp` | 1600 × 711 | 270,678 | `e3b1ce08d19577bde1c3191cf3148ec1bba0d825c20dbdd7fefa667c17736f32` | Exact bytes verified in 0.6.15 archive; standalone upload-location provenance pending |
| B | `REF-B-original.webp` | 1600 × 1600 | 277,092 | `5a900728e55d981626422f03b34c6a27037db29f9d5cad369227a4ca6ef45113` | Exact bytes verified in 0.6.15 archive; standalone upload-location provenance pending |

A/B original-byte verification is distinct from visual acceptance. Neither A nor B is currently visually accepted as a passing 0.8.6 result.

## C/D/E — original user-upload assets verified

Canonical Library package:
`/碎拼软件开发/04_意向图资产/CDE原始意向图/NSS_CDE_original_reference_assets.zip`

- Package size: 137,468 bytes
- Package SHA-256: `5685cd06551b6bf1d446dbc05e4ae58a47a2392134ee13aea4c890cc01bb3054`
- ZIP integrity: PASS (`testzip() = None`)
- The embedded manifest maps exact original upload filenames and records `original_user_upload_verified`.
- Each embedded image's dimensions, byte size and SHA-256 were independently recomputed from the extracted bytes and match the package manifest.

| Style | Canonical filename | Original upload filename in manifest | Dimensions | Bytes | SHA-256 | Status |
|---|---|---|---:|---:|---|---|
| C | `C_原始意向图_上传顺序1.webp` | `image(2).webp` | 948 × 1659 | 59,910 | `e607ef4d808c23c718406b4f0734dcc535017682fd0236b471eaa90053acb36a` | Original user upload recovered and hash verified |
| D | `D_原始意向图_上传顺序2.webp` | `image(3).webp` | 1278 × 1231 | 44,994 | `e7180d26d502be9165b1ce3d9ec0047bac7e2c33a77ebd558a32d23d49cfe08f` | Original user upload recovered and hash verified |
| E | `E_原始意向图_上传顺序3.webp` | `image(4).webp` | 2048 × 704 | 32,000 | `d14fd9e4195789f666cbdc5d8de8eddc013a31ec7ad9a33095c6626a85b215ef` | Original user upload recovered and hash verified |

Do not infer identity from generic filenames in the separate `用户上传原始图_待身份核验` folder. The canonical C/D/E files are the exact byte sequences inside the package above.

## Complete image identity status

- A/B: exact image bytes verified inside the 0.6.15 checkpoint archive and matched to the approved A/B hashes.
- C/D/E: original user-upload byte sequences recovered from the dedicated CDE package; archive integrity and per-image hashes independently verified.
- Therefore all five original image byte identities are available in the project Library.
- The five images have **not yet been committed as binary files to the GitHub repository**. Binary migration and clean-clone hash verification remain open G0 work.
- A combined owner handoff ZIP containing all five originals and a SHA-256 manifest should be distributed to endpoints that cannot access the Library.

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


## Combined five-image handoff ZIP — independently re-verified 2026-12-12
- Library path: `/碎拼软件开发/04_意向图资产/NSS-ABCDE-ORIGINAL-REFERENCES-COMPLETE-20261212.zip`
- Size: 684,702 bytes
- SHA-256: `575f8d5fd946a5b9132595ca2765997eed6bf000107c3d4bb9cb62117d91d740`
- ZIP integrity: PASS, 7 entries.
- Extracted all five images; dimensions and SHA-256 exactly match the register above.
- This is a complete owner handoff package in the Library. The five individual binaries are still not committed to GitHub.


## 2026-12-12 仓库建设更新（当前口径）

五张原图已逐字节导入 `references/originals/`，机器清单为 `references/originals/MANIFEST.json`。旧文中“原图尚未提交”的表述是本轮前的历史状态；以此更新、HANDOFF及最终远端commit为准。唯一图像基准和逐项视觉检查见 `references/README.md` 与 `governance/VISUAL-ACCEPTANCE.md`；协同控制见 `governance/CONTROL-MANUAL.md`。G0仍未通过。治理文档/原图迁移可依用户本轮仓库建设授权集成，不代表源代码基线批准。
