# Current Handoff — Pre-start Audit

Updated: 2026-12-12
Repository: https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio
Default branch: `main`
Governance branch: `governance/prestart-audit-20261212`

## Pre-start audit
- Full readiness findings and authorization boundary: `governance/PRE-START-SELF-AUDIT-2026-12-12.md`.
- Verdict: LIMITED GO — G0 read-only recovery/audit only; normal source-code development is not yet authorized.

## Authoritative product control
- Full V2.0 master specification: `docs/master-spec/NSS_Product_Requirements_Technical_Control_Master_V2.0.md`.
- Mandatory execution plan: `governance/DEVELOPMENT-ROADMAP-AND-ACCEPTANCE-GATES.md`.
- Append-only gate decisions: `governance/ACCEPTANCE-LOG.md`.
- A/B/C/D/E image source register: `references/ABCDE-ORIGINAL-IMAGE-REGISTER.md`.

## Current verified state
- GitHub repository is public; default branch is `main`.
- At the initial audit snapshot, `main` contained three text documents. A documentation-only copy of the pre-start audit report was subsequently committed to main by mistake; main now has four documentation files, but still no application source modules, tests, build files, lockfiles, or CI workflows.
- Governance and V2.0 files are in PR #8 branch `governance/prestart-audit-20261212`, not yet merged into main.
- PR #8 is open and was last observed mergeable with main. No reviews are currently recorded; fetch live status before merge.
- 0.8.6-dev checkpoint records source archive SHA-256 `c1eceddf83c66579d54ba569480834c3542652e19a7ae68ea16c31da8ff677c6` and wheel SHA-256 `6b6748fbd28edf5f9fb272350eb8c68c0ae324ce7b8fbba00761105a193bb762`, with 223/223 manifest and ZIP CRC reported PASS. These binaries were not found in the GitHub tree or the full project Library listing performed in this pre-start audit. Their actual bytes therefore still require retrieval and independent verification.
- 0.8.6-dev is not visually accepted: its 120 m² A/B diagnostics remain below the 70–80% human visual target; A concavity/compactness and adjacency are open.
- A/B image hashes are verified inside historical source archives. C/D/E filenames and dimensions are listed in the strict reference policy, but raw C/D/E bytes were not found in the designated original-image folder; the folder currently contains 40 generic-named user-upload images requiring identity matching. The five-image ABCDE binary pack is NOT COMPLETE.
- V2.0 explicitly cancels seamless base-unit generation, tiling and export. Do not reintroduce these older features.

## Current authorization boundary
- Only G0 read-only recovery/audit is open. No source-code writing is authorized.
- Other endpoints may begin a **read-only G0 recovery/audit** after confirming they can read the V2.0 specification, PR #8, Issue #6, Issue #7, and Library source assets.
- No source baseline promotion, G1–G6 implementation, or formal release is authorized until G0 receives a written PASS and the owner approves the baseline.
- One active writer per Issue. Other endpoints are read-only unless separate, non-overlapping Issues are explicitly created and assigned.
- Public repository visibility does not grant write access. Each endpoint must test its own authenticated GitHub write permission without making a test commit to main.

## Immediate G0 requirements
1. Retrieve the exact 0.8.6-dev source archive and wheel from the endpoint/session that produced them; upload them to the approved project Library candidate folder or attach them to Issue #6. Preserve original bytes.
2. Recompute archive/wheel SHA-256, ZIP CRC, manifest and wheel/source correspondence independently.
3. Complete candidate ancestry and source-tree comparison against relevant earlier checkpoints and later candidates.
4. Recover exact user originals A/B/C/D/E; record source file IDs/paths, dimensions, bytes and SHA-256. Never substitute generated/web imagery.
5. Submit one baseline recommendation separating code-recovery checkpoint from algorithmic production acceptance. Reuse modules only after review; V2.0 architecture/visual requirements remain controlling.
6. Stop and request G0 whole-stage review.

## Known open issue
Issue #1 (A/B generator route and approval gate) is P0 but must remain blocked for implementation until G0 identifies and imports the correct source tree. Its audit findings are important preservation requirements and should be translated into regression tests after source recovery.

## Handoff protocol
Every endpoint reads `AGENTS.md`, `SYNC-PROTOCOL.md`, `TASK-BOARD.md`, `CURRENT-VERSION.json`, and this file before work. Work only on a task-specific branch from latest main. Submit PR with exact base/head SHAs, changed files, reproducible commands, raw test logs, metrics, failure cases, visual evidence using exact originals, and limitations.
