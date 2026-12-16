# G2-08 — Archived 120m² Single-Piece 2D Stock-Fit Revalidation

Date: 2026-12-16  
Owner: ChatGPT / Chat  
Issue: #61  
PR: [#70](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/pull/70)  
CI: [Run #49727002407](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49727002407)  
Commit: `ebd86087547f5d75abb5ed5368826eda9f200bc5`

Status: **G2-08 DONE / PASS (read-only 2D fit revalidation). Overall G2 remains NOT VERIFIED; G3 remains BLOCKED.**

## 1. Scope

Read and revalidate the frozen 120m² G0 seed23 output only:
- Geometry: `development/records/G0-FIVE-JUNCTIONS/large/A-120m2-seed23-geometry.json`
- Report: `development/records/G0-FIVE-JUNCTIONS/large/A-120m2-seed23-report.json`
- Frozen 2D fit helper: `development/records/AB-VISUAL-RESTORE/stock_fit_continuous.py`

No generator, seed, layout or geometry was run or changed. The audit reconstructs each archived face from its owning edges, checks its polygon and report-order binding, then reruns the existing deterministic continuous-rotation stock-fit function.

## 2. Results — all 761 faces

| Check | Result |
|---|---:|
| Archived faces | 761 |
| Reconstructed valid polygons | 761 / 761 |
| Per-face report order bound by area | PASS (max delta ≤ 0.05 mm²) |
| Raw stock 1200×600 mm | **761 / 761 fit** |
| Historical net fixture 1170×570 mm | **761 / 761 fit** |
| Archived raw-stock metrics reproduced | 761 / 761 |
| Archived net-fixture flags reproduced | 761 / 761 |
| Effective-width floor 200 mm | **761 / 761 pass** |
| Minimum effective width | **203.394023 mm** |
| Maximum effective width | 481.712358 mm |
| Worst raw-stock best-violation | -31.318794 mm |
| Archived `net_blocked` | 0 |

The stored raw-stock metrics (best violation, best rotation, bounding width/height and evaluated-angle count) reproduced within (10^{-7}) of the archived report for all 761 faces. The historical 1170×570 net-fixture boolean also reproduced for all faces.

The 1200×600 dimensions are the raw 2D design stock constraint. 1170×570 is the historical net fixture recorded by G0; it is not claimed to be a verified supplier's usable outline.

## 3. G1 piece-fit binding remains blocked — intentionally

The frozen G1 `stockSpec` schema requires a strictly positive `height_mm`. The archived 120m² report contains no stock height or verified vendor specification. The geometry also contains no original CAD `input_sha256`, `source_entities` or `source_spans`.

Therefore:
- The 2D fit revalidation is PASS for the archived geometry.
- Original CAD provenance remains **NOT VERIFIED**.
- A production G1 `evaluate_piece_fit` request is **not ready**.
- No dummy thickness, vendor identity, kerf or allowance is invented.

This is not a 3D cutting or batch nesting result. Those operations remain G5 scope.

## 4. CI verification

GitHub Actions Run #49727002407 — **SUCCESS**:
- G2 regression suite: **89/89 PASS** in 40.305 seconds.
- G2-08 new tests: **6/6 PASS**.
- G1 schema validation: PASS.
- Governance integrity: PASS.
- Recovery integrity: PASS (CRC; 223 source-manifest entries; 64 wheel package files).
- Governance unit tests: **30/30 PASS** in 2.040 seconds.
- Named attribution: **29 update logs / 66 changed paths PASS**.

## 5. Disposition

- **G2-08: DONE / PASS** for the archived 120m² single-piece 2D fit evidence.
- **G2 overall: NOT VERIFIED** because the exact original 120m² CAD provenance, production tolerance approval, real supplier stock height/specification and production G0→G1 generate runtime are still missing.
- **G3: BLOCKED**.

Do not rerun the G0 generator or regenerate ABCDE to repeat this check. The 2D fit audit is complete for the archived sample; it does not replace the missing source CAD or vendor specification.
