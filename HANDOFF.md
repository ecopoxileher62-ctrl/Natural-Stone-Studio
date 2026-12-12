# Current Handoff

Updated: 2026-12-12  
Repository: https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio  
Default branch: `main`  
Governance branch: `governance/github-sync-bootstrap`

## Current verified repository state
- Repository exists and is public.
- Default branch is `main`.
- Existing README establishes product constraints and reports 0.8.5-dev as the last candidate reviewed.
- Existing README explicitly states the full application source tree is still pending import.
- The current repository is therefore not yet verified as a complete buildable software repository.

## Important migration evidence discovered outside GitHub
- Master specification: `NSS_开发总纲与需求追踪主控_V1.0_20261209.md`.
- Historical handoff: `HANDOFF-0.6.18.md`.
- BASE-01 audit: `BASE-01_PARTIAL_AUDIT_20261210.md`.
- Source manifests exist for 0.6.77 through 0.6.98, including A/B image hashes and source file inventories.
- 0.6.15, 0.6.16 experimental, 0.6.37, M9-07 Stage 4, and later candidate archives require provenance-aware comparison. Do not select a baseline by filename or version number alone.
- Approved A/B image hashes recorded in project materials:
  - A: `e3b1ce08d19577bde1c3191cf3148ec1bba0d825c20dbdd7fefa667c17736f32`
  - B: `5a900728e55d981626422f03b34c6a27037db29f9d5cad369227a4ca6ef45113`
  Their actual original image bytes must be independently recovered and checked before being declared migrated.

## Next work
1. Inventory every available archive, source package, patch, wheel, report, image, and conversation export.
2. Compute SHA-256 and inspect file trees; identify duplicates and candidate ancestry.
3. Determine one authoritative source baseline with an explicit owner-approved decision.
4. Import verified source and tests without overwriting the existing repository history.
5. Recover original user-uploaded images and verify their hashes.
6. Migrate master specifications, decisions, reports, and conversation history with provenance.
7. Configure branch protection and cross-agent sync testing.

## Rules for receiving agents
Read `AGENTS.md`, `SYNC-PROTOCOL.md`, `TASK-BOARD.md`, and this file before acting. Start with a read-only inventory. Do not declare migration complete or update the formal version pointer without evidence.


## V2.0 development governance added
- Roadmap and mandatory stage gates: `governance/DEVELOPMENT-ROADMAP-AND-ACCEPTANCE-GATES.md`.
- Append-only technical acceptance log: `governance/ACCEPTANCE-LOG.md`.
- Current active task: [G0 Issue #6 — Recover 0.8.6-dev and lock authoritative baseline](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/issues/6).
- Current HOLD point: G0. G1–G5 remain blocked until sequential acceptance.
- Governance PR #4 remains open and GitHub currently reports mergeable=false; do not assume these changes are on main.
- No software source baseline has been accepted or promoted. No production release is claimed.
