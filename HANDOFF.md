# Current Handoff — Pre-start Audit

Updated: 2026-12-12
Repository: https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio
Default branch: `main`
Governance branch: `governance/prestart-audit-20261212`

## Authoritative product control
- Full V2.0 master specification: `docs/master-spec/NSS_Product_Requirements_Technical_Control_Master_V2.0.md`.
- Mandatory execution plan: `governance/DEVELOPMENT-ROADMAP-AND-ACCEPTANCE-GATES.md`.
- Append-only gate decisions: `governance/ACCEPTANCE-LOG.md`.
- A/B/C/D/E image source register: `references/ABCDE-ORIGINAL-IMAGE-REGISTER.md`.

## Current verified state
- GitHub repository is public; default branch is `main`.
- `main` currently contains only three text documents: `README.md`, `DEVELOPMENT-CHECKPOINT.md`, and `GENERATOR-REGRESSION-AUDIT-2026-12-12.md`. No application source modules, tests, build files, lockfiles, or CI workflows are present.
- Governance and V2.0 files are in PR #8 branch `governance/prestart-audit-20261212`, not yet merged into main.
- PR #8 is open. GitHub mergeability has varied between API reads; always fetch its live status. No reviews are currently recorded.
- 0.8.6-dev checkpoint records source archive SHA-256 `c1eceddf83c66579d54ba569480834c3542652e19a7ae68ea16c31da8ff677c6` and wheel SHA-256 `6b6748fbd28edf5f9fb272350eb8c68c0ae324ce7b8fbba00761105a193bb762`, with 223/223 manifest and ZIP CRC reported PASS. These binaries were not found in the GitHub tree or the full project Library listing performed in this pre-start audit. Their actual bytes therefore still require retrieval and independent verification.
- 0.8.6-dev is not visually accepted: its 120 m² A/B diagnostics remain below the 70–80% human visual target; A concavity/compactness and adjacency are open.
- A/B exact bytes are verified inside the 0.6.15 checkpoint and match approved hashes. C/D/E originals are recovered from `/碎拼软件开发/04_意向图资产/CDE原始意向图/NSS_CDE_original_reference_assets.zip` (137,468 bytes; SHA-256 `5685cd06551b6bf1d446dbc05e4ae58a47a2392134ee13aea4c890cc01bb3054`; ZIP integrity PASS). C/D/E image bytes and dimensions independently match the embedded manifest. All five original image byte identities are therefore available and verified in the Library/source packages; a combined ABCDE package is now created. GitHub binary migration is still pending.
- V2.0 explicitly cancels seamless base-unit generation, tiling and export. Do not reintroduce these older features.

## Current authorization boundary
- Only G0 is open.
- Other endpoints may begin a **read-only G0 recovery/audit** after confirming they can read the V2.0 specification, PR #4, Issue #6, and Library source assets.
- No large-scale core-generator rewrite, source baseline promotion, G1 implementation, or formal release is authorized until G0 receives a written PASS and the owner approves the baseline.
- One active writer per Issue. Other endpoints are read-only unless separate, non-overlapping Issues are explicitly created and assigned.
- Public repository visibility does not grant write access. Each endpoint must test its own authenticated GitHub write permission without making a test commit to main.

## Immediate G0 requirements
1. Retrieve the exact 0.8.6-dev source archive and wheel from the endpoint/session that produced them; upload them to the approved project Library candidate folder or attach them to Issue #6. Preserve original bytes.
2. Recompute archive/wheel SHA-256, ZIP CRC, manifest and wheel/source correspondence independently.
3. Complete candidate ancestry and source-tree comparison against relevant earlier checkpoints and later candidates.
4. Verify the complete ABCDE image register against the combined handoff package; preserve source paths, dimensions, byte sizes and SHA-256. Import binary images into GitHub only if repository policy and available upload route support byte-exact upload; otherwise retain the immutable package and manifest for endpoint handoff.
5. Submit one baseline recommendation separating code-recovery checkpoint from algorithmic production acceptance. Reuse modules only after review; V2.0 architecture/visual requirements remain controlling.
6. Stop and request G0 whole-stage review.

## Known open issue
Issue #1 (A/B generator route and approval gate) is P0 but must remain blocked for implementation until G0 identifies and imports the correct source tree. Its audit findings are important preservation requirements and should be translated into regression tests after source recovery.

## Handoff protocol
Every endpoint reads `AGENTS.md`, `SYNC-PROTOCOL.md`, `TASK-BOARD.md`, `CURRENT-VERSION.json`, and this file before work. Work only on a task-specific branch from latest main. Submit PR with exact base/head SHAs, changed files, reproducible commands, raw test logs, metrics, failure cases, visual evidence using exact originals, and limitations.


## Reference asset audit update — 2026-12-12
- A/B exact image bytes were extracted from the 0.6.15 checkpoint archive (archive SHA-256 f96c71c70f630d8960fb680146b91545d9748f26d9865724229dc5cc7fa099de; ZIP integrity PASS) and match the approved hashes. Standalone upload-location provenance remains pending.
- C/D/E original user-upload images were recovered from Library package `04_意向图资产/CDE原始意向图/NSS_CDE_original_reference_assets.zip` (137,468 bytes; SHA-256 5685cd06551b6bf1d446dbc05e4ae58a47a2392134ee13aea4c890cc01bb3054; ZIP integrity PASS). All three image dimensions and SHA-256 values were independently verified.
- The previous register statement that C/D/E raw bytes were unrecovered is superseded. The exact CDE files are in this package; similarly named files in another folder are not interchangeable.
- None of the five image binaries has yet been committed to GitHub. G0 must migrate them with a clean-clone hash verification.
- The 0.8.6-dev source archive and wheel are still missing from the project Library listing and GitHub tree; G0 cannot complete without recovering those exact bytes or an owner-approved alternate baseline.


## Combined five-image handoff ZIP — independently re-verified 2026-12-12
- Library path: `/碎拼软件开发/04_意向图资产/NSS-ABCDE-ORIGINAL-REFERENCES-COMPLETE-20261212.zip`
- Size: 684,702 bytes
- SHA-256: `575f8d5fd946a5b9132595ca2765997eed6bf000107c3d4bb9cb62117d91d740`
- ZIP integrity: PASS, 7 entries.
- Extracted all five images; dimensions and SHA-256 exactly match the register above.
- This is a complete owner handoff package in the Library. The five individual binaries are still not committed to GitHub.
