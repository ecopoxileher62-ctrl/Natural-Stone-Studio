# ABCDE Original Image Verification — Round 2

Date: 2026-12-12
Status: PASS for original byte recovery and hash verification; NOT COMPLETE for GitHub binary migration.

## Source packages

### A/B
- Source: `/碎拼软件开发/02_开发检查点/NSS-development-checkpoint-0.6.15.zip`
- Size: 3,904,567 bytes
- SHA-256: `f96c71c70f630d8960fb680146b91545d9748f26d9865724229dc5cc7fa099de`
- ZIP integrity: PASS
- A and B embedded image files independently extracted and rehashed.

### C/D/E
- Source: `/碎拼软件开发/04_意向图资产/CDE原始意向图/NSS_CDE_original_reference_assets.zip`
- Size: 137,468 bytes
- SHA-256: `5685cd06551b6bf1d446dbc05e4ae58a47a2392134ee13aea4c890cc01bb3054`
- ZIP integrity: PASS (`testzip() = None`)
- Embedded manifest identifies exact user-upload originals; image dimensions, byte sizes and SHA-256 independently recomputed and matched.

## Five original image identities

| Style | Canonical filename | Dimensions | Bytes | SHA-256 | Verification |
|---|---|---:|---:|---|---|
| A | `REF-A-original.webp` | 1600×711 | 270,678 | `e3b1ce08d19577bde1c3191cf3148ec1bba0d825c20dbdd7fefa667c17736f32` | PASS |
| B | `REF-B-original.webp` | 1600×1600 | 277,092 | `5a900728e55d981626422f03b34c6a27037db29f9d5cad369227a4ca6ef45113` | PASS |
| C | `C_原始意向图_上传顺序1.webp` | 948×1659 | 59,910 | `e607ef4d808c23c718406b4f0734dcc535017682fd0236b471eaa90053acb36a` | PASS |
| D | `D_原始意向图_上传顺序2.webp` | 1278×1231 | 44,994 | `e7180d26d502be9165b1ce3d9ec0047bac7e2c33a77ebd558a32d23d49cfe08f` | PASS |
| E | `E_原始意向图_上传顺序3.webp` | 2048×704 | 32,000 | `d14fd9e4195789f666cbdc5d8de8eddc013a31ec7ad9a33095c6626a85b215ef` | PASS |

## Combined owner handoff package

- Filename: `NSS-ABCDE-ORIGINAL-REFERENCES-COMPLETE-20261212.zip`
- Size: 684,702 bytes
- SHA-256: `575f8d5fd946a5b9132595ca2765997eed6bf000107c3d4bb9cb62117d91d740`
- ZIP integrity: PASS (7 entries)
- Contains exact original image bytes, README and MANIFEST.
- Uploaded to persistent Library path: `/碎拼软件开发/04_意向图资产/NSS-ABCDE-ORIGINAL-REFERENCES-COMPLETE-20261212.zip`.

## Interpretation and remaining boundary

- The five original image byte identities are now available and hash-verified from the recorded source packages.
- This does not prove that automatic image learning, vectorization, style profile construction, generation integration, cross-boundary generalization or 120 m² visual acceptance has passed.
- The five binary images are not yet committed to GitHub. GitHub binary upload and clean-clone hash verification remain open G0 work.
- A/B standalone upload-location provenance remains a secondary traceability item; the exact A/B bytes match the approved project hashes. C/D/E package manifest explicitly records the original user-upload filenames.
- Never replace these images with generated, network, stock, redrawn, cropped or recompressed versions.
