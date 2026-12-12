# Pre-start Self-Audit — Natural Stone Studio

Date: 2026-12-12  
Audit branch: `governance/prestart-audit-20261212`  
Governance PR: #8  
Scope: repository structure, V2.0 control, development gates, source/assets, multi-endpoint readiness.

## Executive verdict

**LIMITED GO — G0 READ-ONLY RECOVERY/AUDIT ONLY. NOT READY FOR SOURCE-CODE DEVELOPMENT.**

The governance package is internally aligned after this audit and is submitted in PR #8. The software repository itself is not yet a complete buildable source repository. Several hard prerequisites remain NOT VERIFIED.

## 1. Checks completed

| Check | Result | Evidence |
|---|---|---|
| V2.0 master spec present | PASS (document presence/content structure) | 1,063 lines; Chapters 1–17 and final ruling present in PR #8 |
| V2.0 critical product rules reviewed | PASS | Single-reference principle; 70–80% visual target; ≥5 genuine edges; 0 mm default joint; P/M/S 35/50/15; overlapping size bands not to be guessed; raw-block constraints; three quality gates; DXF layer/entity rules |
| V2.0 supersession captured | PASS | V2.0 §1.3 cancels seamless base-unit generation/tiling/repetition/export; roadmap/README/DECISIONS prohibit reintroduction |
| G0–G6 roadmap | PASS | Six sequential phases, explicit HOLD points, V2.0 requirements traceability matrix, deliverables and evidence template |
| Chief technical acceptance log | PASS | Append-only log initialized; all phases correctly NOT VERIFIED/BLOCKED |
| G0 issue scope | PASS | Issue #6 now requires exact 0.8.6 binary recovery, source comparison, ABCDE identity, reuse/replace matrix and baseline proposal |
| Repository sync prerequisite | PASS | Issue #7 requires branch protection, governance CI and independent clone/three-endpoint smoke test |
| P0 regression issue protection | PASS | Issue #1 blocked from duplicate implementation until G0 verifies exact source |
| Clean governance PR base | PASS | PR #8 branch was created from current main; compare shows 17 commits ahead, 0 behind |
| Main branch scope | PASS | Current main tree contains exactly three files: README.md, DEVELOPMENT-CHECKPOINT.md, GENERATOR-REGRESSION-AUDIT-2026-12-12.md |

## 2. Remaining blockers — do not mark complete

### B1 — Governance PR not merged
- PR #8 is open and was last observed mergeable.
- It contains the V2.0 master spec and governance package, but those files are not yet on main.
- PR #4 is an older divergent/superseded governance PR and must not be merged instead of PR #8.
- Until PR #8 is merged, receiving endpoints must explicitly checkout/read branch `governance/prestart-audit-20261212`; do not assume main contains V2.0.

### B2 — Application source tree missing from GitHub
- Main has no application modules, tests, package/build files, dependency lock, or CI workflow.
- This is a hard blocker for normal coding, clean builds, CI and reproducible releases.

### B3 — 0.8.6-dev binaries unavailable for independent verification
The main checkpoint records:
- Source ZIP `NSS-0.8.6-dev-reference-routing-fix.zip`, SHA-256 `c1eceddf83c66579d54ba569480834c3542652e19a7ae68ea16c31da8ff677c6`.
- Wheel `natural_stone_studio-0.8.6.dev0-py3-none-any.whl`, SHA-256 `6b6748fbd28edf5f9fb272350eb8c68c0ae324ce7b8fbba00761105a193bb762`.
- Checkpoint reports 223/223 manifest entries and ZIP CRC pass, and 64/64 wheel/source files identical.

The exact ZIP and wheel were not found in the current GitHub tree or the complete paginated project Library listing checked on 2026-12-12. These hashes remain checkpoint-reported until the exact binaries are retrieved from the originating endpoint/session and independently rehashed.

### B4 — ABCDE original image binaries incomplete
- A/B exact byte hashes are present in historical checkpoint archives and match recorded approved hashes; standalone original-user-upload provenance still needs matching.
- C/D/E filenames/dimensions are recorded by strict reference policy, but their exact original bytes were not found in the designated original-image folder.
- That folder contains 40 generic-named user-upload images requiring identity matching; filenames alone cannot prove A/B/C/D/E identity.
- No five-image ABCDE binary package is complete. No generated, network, stock, redrawn or recompressed substitute is permitted.

### B5 — Branch protection and CI not verified
- Branch-protection API returned 403 to the available integration; status is NOT VERIFIED, not assumed enabled or disabled.
- Main has no `.github` workflow directory; governance CI is not present.
- Issue #7 assigns the repository owner the manual branch-protection verification/configuration step and requires CI plus two-independent-clone/three-endpoint smoke test.
- No claim of automatic or real-time synchronization is permitted.

### B6 — Endpoint permissions and ownership not tested
- Public visibility allows read/clone but does not grant write permission.
- Codex, Work and ChatGPT each need an authenticated read test and a safe feature-branch write/PR test.
- Issue #6 currently has no assignee. One endpoint must be explicitly nominated as the G0 integration owner; other endpoints may provide independent read-only findings or separate non-overlapping subtasks.

### B7 — 0.8.6-dev visual status is not accepted
The checkpoint's 120 m² A/B machine diagnostics remain below the user's 70–80% human visual target. A concavity/compactness and adjacency remain unresolved. Geometry metrics do not equal visual approval. No G3/G4 or production pass is implied.

## 3. Important V2.0 alignment decisions

1. V2.0 §1.3 cancels seamless base-unit generation, base-unit tiling/repetition and export. This supersedes older requests for base units.
2. One generation uses one selected reference image by default. A/B/C/D/E are separate reference identities; do not blend styles unless the user explicitly approves a future controlled blend.
3. P/M/S size bands overlap; do not invent mutually exclusive classification thresholds.
4. V2.0 does not settle every numeric threshold (semantic-edge angle/window, aspect ratio, acute-angle/neck/curvature limits). These remain decision items; legacy values are not automatically binding.
5. Manufacturer raw-block constraints must participate during generation and include single-piece fit, thickness/3D feasibility, batch layout and failure reporting; not just post-generation filtering.
6. Design, fabrication and construction/drawing quality gates remain independent.

## 4. Authorization after this audit

**Allowed now:**
- Read-only G0 source/archive/image inventory and provenance recovery.
- Retrieve the exact 0.8.6-dev ZIP/wheel from the producing endpoint and attach/upload original bytes.
- Independently compare historical candidate archives and prepare evidence.
- Match the original user-uploaded A/B/C/D/E image files by provenance, dimensions and SHA-256.
- Review PR #8 and report any V2.0 conflict.

**Not allowed yet:**
- Large-scale source-code changes or generator rewrites.
- Promoting any source baseline to main.
- G1 architecture implementation or G2 algorithm implementation.
- Treating the 0.8.6-dev candidate as visually accepted or production-ready.
- Claiming ABCDE binary asset migration complete.
- Claiming three-endpoint synchronization is proven.

## 5. Release conditions for normal coding

Before normal parallel source-code development:
1. PR #8 merged safely into main.
2. Exact 0.8.6-dev source ZIP and wheel retrieved and independently verified.
3. G0 baseline recommendation reviewed; ChatGPT chief technical PASS and owner approval recorded.
4. Approved source tree imported to GitHub and clean checkout build/test verified.
5. Issue #7 branch protection, governance CI and independent clone/three-endpoint smoke test completed.
6. One active writer/owner per Issue and explicit branch/PR ownership in place.

Until all conditions above are satisfied, the correct project status is **G0 READ-ONLY AUDIT ONLY**.

## 6. Audit limitation

This audit verifies GitHub metadata/tree and available Library file listings/control records. It does not independently execute the missing 0.8.6-dev source, inspect its runtime, or visually approve the generated paving. Those require the exact source package and original image binaries.
