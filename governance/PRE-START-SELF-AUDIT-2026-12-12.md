> 历史审计快照，保留当时结论。PR #9/#11/#12已合并，原图已入库。当前状态见HANDOFF.md、TASK-BOARD.md及governance/PROJECT-STATE.json；不可把本文历史缺项当作当前事实。

# Pre-start Self-Audit — Natural Stone Studio

Date: 2026-12-12  
Scope: repository structure, V2.0 controls, development gates, source candidates, original reference assets, multi-endpoint readiness.

## Executive verdict

**LIMITED GO — G0 RECOVERY/AUDIT + EXACT ABCDE ASSET MIGRATION ONLY. NOT READY FOR PRODUCT SOURCE-CODE DEVELOPMENT.**

The governance package is prepared on PR #9. The repository is not yet a buildable software source repository. G0 is the only open product phase. This audit distinguishes verified files/bytes from checkpoint-reported claims.

## 1. Verified checks

| Check | Result | Evidence |
|---|---|---|
| V2.0 master specification | PASS — document integrity/presence | 1,063 lines, Chapters 1–17 and final ruling present on PR #8 branch |
| Product constraints | PASS — governance coverage | Single selected reference per run; 70–80% human visual target; ≥5 genuine edges; 0 mm joint default; P/M/S area targets; stock constraints; three quality gates; DXF requirements |
| V2.0 supersession | PASS | V2.0 §1.3 cancels seamless base-unit generation, tiling, repetition and export |
| Roadmap | PASS — governance document | G0–G6 sequential HOLD gates; V2.0 chapter traceability; deliverables and evidence template |
| Acceptance log | PASS — initialized | All gates are NOT VERIFIED/BLOCKED; no software phase falsely marked PASS |
| G0 Issue #6 | PASS — scope defined | Exact 0.8.6 source recovery, candidate comparison, P0 regression verification, ABCDE assets, baseline recommendation |
| Repository governance Issue #7 | PASS — scope defined | Main protection, governance CI and independent clone/three-endpoint smoke test |
| P0 Issue #1 | PASS — duplicate implementation prevented | P0 findings are to be verified against 0.8.6 under G0 before any duplicate fix |
| A/B source bytes | PASS — hash verified | Extracted from 0.6.15 checkpoint; ZIP integrity PASS; hashes match approved project identities |
| C/D/E original bytes | PASS — hash verified | Recovered from canonical CDE Library ZIP; ZIP integrity, dimensions and per-image SHA-256 independently verified |

## 2. Current repository and PR state

- Repository: public; default branch: `main`.
- Current main contains README, DEVELOPMENT-CHECKPOINT, GENERATOR-REGRESSION-AUDIT, and this pre-start audit note (four text files). It has **no application source modules, tests, packaging metadata, dependency lock or CI workflow**.
- PR #8 is the intended governance PR. It contains V2.0, G0–G6 plan, decisions, sync protocol, asset register and migration evidence.
- The main branch received a documentation-only self-audit commit while PR #8 was open. No product source was changed. This created a same-path add/add divergence; PR #8 must incorporate the latest main commit and resolve the audit document before merge.
- PR #4 is an older superseded governance PR. Do not merge PR #4; use PR #8 after conflict resolution.
- Do not assume branch-only files are on main until PR #8 is merged.

## 3. Remaining blockers

### B1 — Governance PR #8 not merged
- V2.0 and control files are not yet fully integrated into main.
- PR #8 must be rebased/merged with latest main and rechecked for conflicts.
- PR #4 is superseded and should not be merged.

### B2 — Application source tree missing from GitHub
- No buildable application source tree, tests or CI exists on main.
- No product-code development can safely continue from a clean GitHub clone yet.

### B3 — 0.8.6-dev source ZIP and wheel unavailable
The main checkpoint records:
- ZIP `NSS-0.8.6-dev-reference-routing-fix.zip`, SHA-256 `c1eceddf83c66579d54ba569480834c3542652e19a7ae68ea16c31da8ff677c6`.
- Wheel `natural_stone_studio-0.8.6.dev0-py3-none-any.whl`, SHA-256 `6b6748fbd28edf5f9fb272350eb8c68c0ae324ce7b8fbba00761105a193bb762`.
- Checkpoint reports 223/223 manifest entries and ZIP CRC pass, and 64/64 wheel/source files byte-identical.

The exact ZIP and wheel were not found in the GitHub tree or the inspected project Library source/checkpoint/candidate/release folders. The recorded hashes remain checkpoint-reported until the exact binaries are retrieved from the originating Codex/development workspace or uploaded by the owner and independently rehashed. **This is the main G0 blocker.**

### B4 — ABCDE identities verified; GitHub binary migration pending
- A: 1600×711, 270,678 bytes, SHA-256 `e3b1ce08d19577bde1c3191cf3148ec1bba0d825c20dbdd7fefa667c17736f32`.
- B: 1600×1600, 277,092 bytes, SHA-256 `5a900728e55d981626422f03b34c6a27037db29f9d5cad227a4ca6ef45113`.
- A/B were extracted from the 0.6.15 checkpoint ZIP (3,904,567 bytes; SHA-256 `f96c71c70f630d8960fb680146b91545d9748f26d9865724229dc5cc7fa099de`; ZIP integrity PASS). Standalone original-upload path mapping remains pending.
- C: 948×1659, 59,910 bytes, SHA-256 `e607ef4d808c23c718406b4f0734dcc535017682fd0236b471eaa90053acb36a`.
- D: 1278×1231, 44,994 bytes, SHA-256 `e7180d26d502be9165b1ce3d9ec0047bac7e2c33a77ebd558a32d23d49cfe08f`.
- E: 2048×704, 32,000 bytes, SHA-256 `d14fd9e4195789f666cbdc5d8de8eddc013a31ec7ad9a33095c6626a85b215ef`.
- C/D/E were extracted from `/碎拼软件开发/04_意向图资产/CDE原始意向图/NSS_CDE_original_reference_assets.zip` (137,468 bytes; SHA-256 `5685cd06551b6bf1d446dbc05e4ae58a47a2392134ee13aea4c890cc01bb3054`; ZIP integrity PASS). Embedded manifest identifies the original user-upload sequence.
- All five source image identities are hash-verified in their source packages. **None of the five binary image files has yet been committed to GitHub.** G0 must migrate exact bytes and verify them from a clean clone. No generated or web substitute.

### B5 — Main branch protection and CI not verified
- GitHub rulesets query returned an empty list.
- Branch-protection API returned 403 to the connected integration; branch protection is NOT VERIFIED, not assumed enabled or disabled.
- No `.github/workflows` CI workflow is present.
- Issue #7 requires owner verification/configuration, governance CI and two-clone/three-endpoint smoke test.

### B6 — Endpoint permissions and active ownership not tested
- Public read access does not imply write access.
- Codex, Work and ChatGPT must each verify authenticated read and feature-branch/PR write capability.
- Issue #6 has no confirmed single active owner. Nominate one G0 writing owner; other endpoints remain read-only for overlapping paths.

### B7 — Visual acceptance remains NOT ACCEPTED
- 0.8.6-dev's reported 120 m² A/B diagnostics remain below the user's 70–80% human visual target; A concavity/compactness and adjacency remain unresolved.
- Geometry metrics or source-byte verification do not constitute visual acceptance.

## 4. V2.0 alignment decisions

1. V2.0 §1.3 cancels seamless base-unit generation, tiling, repetition and export. Older requirements are superseded.
2. One generation run uses one selected reference by default; A/B/C/D/E profiles remain independent.
3. P/M/S size bands overlap; do not invent mutually exclusive thresholds.
4. Semantic-edge angle/window, aspect ratio, acute-angle, neck-width and curvature thresholds not explicitly locked by V2.0 remain decision items.
5. Raw-block constraints must participate during generation and include single-piece fit, thickness/3D feasibility, batch nesting and failure reporting.
6. Design, fabrication and construction/drawing quality gates are independent.

## 5. Authorization

**Allowed now**
- Read-only G0 source/archive/Library inventory, hash verification and source-tree comparison.
- Recover exact 0.8.6-dev ZIP/wheel from the producing endpoint and upload originals to the Library.
- Verify historical candidate lineage and P0 A/B fixes without editing product source.
- Migrate the five verified original image bytes to GitHub on a dedicated G0 branch, without recompression, then verify from a clean clone.
- Review PR #8 and report conflicts or V2.0 discrepancies.

**Not allowed yet**
- Large-scale product source changes or generator rewrites.
- Baseline promotion before G0 PASS and owner approval.
- G1 architecture implementation or G2 algorithm implementation.
- Visual sign-off or production-release claims.
- Claiming three-endpoint sync is proven before Issue #7 passes.

## 6. Conditions before normal product-code development

1. PR #8 merged safely into main.
2. Exact 0.8.6-dev source ZIP/wheel recovered and independently verified, or an alternative baseline explicitly approved by the owner.
3. G0 baseline recommendation receives chief technical PASS and owner approval.
4. Approved source tree imported with clean-checkout build and tests.
5. Issue #7 main protection, governance CI and independent clone/three-endpoint smoke test complete.
6. One active writer per Issue and explicit branch/PR ownership.

Until these are satisfied, the correct status is **G0 RECOVERY/AUDIT + EXACT ASSET MIGRATION ONLY — NO PRODUCT SOURCE-CODE DEVELOPMENT**.

## 7. Audit limitations

This audit checks GitHub metadata/tree and available Library packages. It does not execute the missing 0.8.6-dev source, prove its runtime behavior, or visually approve generated paving. Those require the exact source binaries and subsequent G2–G4 testing.
