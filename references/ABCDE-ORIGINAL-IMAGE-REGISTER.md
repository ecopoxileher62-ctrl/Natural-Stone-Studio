# ABCDE Original Reference Image Register

Purpose: preserve the exact user-provided source images used for style learning and visual acceptance. This register is not a substitute for the original image bytes.

## Binding rules

- Every generation job selects exactly one style ID: A, B, C, D, or E. Do not blend profiles.
- Always compare generated paving against the exact original image for that style.
- Never use AI-generated, web-searched, stock, redrawn, cropped, or recompressed images as substitutes.
- Preserve original filenames and bytes. Derivative previews must live outside this directory.
- Record SHA-256, byte size, pixel dimensions, Library provenance, and confirmation state for every original.
- The master specification V2.0 is the highest-priority product and acceptance authority.

## A/B — formal visual standards

The following byte identities were confirmed inside the 0.6.15/0.6.16 checkpoint archives and match the approved hashes recorded in project handoff materials:

| Style | Original filename in checkpoint | Dimensions / bytes | SHA-256 | Status |
|---|---|---:|---|---|
| A | `REF-A-original.webp` | 270,678 bytes | `e3b1ce08d19577bde1c3191cf3148ec1bba0d825c20dbdd7fefa667c17736f32` | HASH VERIFIED IN CHECKPOINT; standalone original-user-upload provenance still pending |
| B | `REF-B-original.webp` | 277,092 bytes | `5a900728e55d981626422f03b34c6a27037db29f9d5cad369227a4ca6ef45113` | HASH VERIFIED IN CHECKPOINT; standalone original-user-upload provenance still pending |

Important: this proves the exact image bytes embedded in those checkpoints match the approved hashes. It does not by itself prove the standalone Library upload file IDs. Do not silently relabel other uploads as A or B.

## C/D/E — user-upload originals

The project’s strict reference policy and STYLE-LEARN-CDE-01 specify the following original user-upload assets:

| Style | Exact original filename | Dimensions | SHA-256 | Status |
|---|---|---:|---|---|
| C | `C_原始意向图_上传顺序1.webp` | 948 × 1659 px | NOT VERIFIED | Source policy identifies original; raw-byte retrieval and checksum pending |
| D | `D_原始意向图_上传顺序2.webp` | 1278 × 1231 px | NOT VERIFIED | Source policy identifies original; raw-byte retrieval and checksum pending |
| E | `E_原始意向图_上传顺序3.webp` | 2048 × 704 px | NOT VERIFIED | Source policy identifies original; raw-byte retrieval and checksum pending |

Do not substitute Library files named `image(2).webp`, `image(3).webp`, or `image(4).webp` based on filename alone. The currently listed files with those names have pixel dimensions that do not match the C/D/E policy dimensions, so they are not accepted as C/D/E originals.

## Visual acceptance protocol

For each A/B/C/D/E run:
1. Bind one and only one style ID and its immutable original image.
2. Display the original unmodified image alongside the actual application output.
3. Record image SHA-256, source filename, CAD boundary, area (formal test: 120 m²), random seed, style-profile version, generator version, and all relevant parameters.
4. Evaluate stone-shape distribution, true edge count, convex/concave complementarity, shared-edge adjacency, seam rhythm, directionality, size rhythm, boundary fit, and visual similarity.
5. Do not claim 70–80% human visual similarity based solely on a machine metric.
6. Keep geometry, fabrication, topology, and drawing-export hard gates independent of visual acceptance.

## Migration state

- V2.0 master specification: copied in full to `docs/master-spec/NSS_Product_Requirements_Technical_Control_Master_V2.0.md`.
- A/B: hashes verified in historical checkpoint archives; binary image assets are not yet separately committed in this pass.
- C/D/E: filenames and dimensions sourced from strict project policy; original binary assets not yet migrated.
- Five-image complete GitHub binary asset set: NOT COMPLETE.
