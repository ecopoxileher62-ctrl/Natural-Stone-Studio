# V2.0 and ABCDE Reference Handoff — 2026-12-12

The complete V2.0 specification is stored in:
`docs/master-spec/NSS_Product_Requirements_Technical_Control_Master_V2.0.md`

The five-image source register is:
`references/ABCDE-ORIGINAL-IMAGE-REGISTER.md`

A partial owner handoff ZIP was created:
- Filename: `NSS-V2-ABCDE-REFERENCE-HANDOFF-20261212.zip`
- Size: 559,438 bytes
- SHA-256: `e8a88908fd4b34b4edbeb478edf3c2c8425acba9723d60fa95a980b47415c17d`
- ZIP integrity: PASS
- Contents: full V2.0 spec, A and B original image bytes, README, MANIFEST.
- Missing: C, D, E original image bytes. They are not silently substituted.

A/B hashes:
- A: `e3b1ce08d19577bde1c3191cf3148ec1bba0d825c20dbdd7fefa667c17736f32`
- B: `5a900728e55d981626422f03b34c6a27037db29f9d5cad369227a4ca6ef45113`

C/D/E original identity is specified in the user's strict policy:
- C: `C_原始意向图_上传顺序1.webp`, 948×1659
- D: `D_原始意向图_上传顺序2.webp`, 1278×1231
- E: `E_原始意向图_上传顺序3.webp`, 2048×704

Do not substitute files named image(2/3/4).webp: the currently listed files with these names have dimensions inconsistent with the C/D/E policy.

Status: V2.0 integrated on the governance PR branch; A/B binaries packaged; C/D/E binary migration pending raw-byte recovery.