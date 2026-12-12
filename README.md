# Natural Stone Studio

Natural Stone Studio is a general-purpose natural-stone paving design and CAD construction-documentation application.

## Highest-priority product authority

Read the complete `docs/master-spec/NSS_Product_Requirements_Technical_Control_Master_V2.0.md` before planning, coding, or accepting work. It supersedes older summaries and V1.0 documents.

Key V2.0 locks:
- General-purpose generation inside arbitrary legal CAD boundaries.
- User-selected single reference image per generation; never blend styles unless the user explicitly enables a future controlled blend.
- 70–80%+ target visual morphology similarity, finally judged by the user.
- At least five real effective edges per stone; no triangles/four-sided stones, four-way nodes, cross-junctions, long continuous seams, wedges, narrow fragments, or malformed boundary stones.
- P/M/S area target 35/50/15 (tolerance 30–40 / 45–55 / 10–20), controlled during generation.
- Default joint width 0 mm.
- Manufacturer raw-block constraints must participate during generation, including individual stone fit, block layout and utilization.
- DXF layers: `0A-景观主线` (ACI 4), `OF-填充` (ACI 251), `0F-铺装编号` (ACI 7).
- Unique shared seams; each seam is a separate PL object and stone regions must be closed and fillable.
- Detailed stone shop drawings, numbering, statistics and manufacturer schedules are mandatory.
- **Seamless base-unit generation, tiling and export are explicitly cancelled by V2.0. Do not reintroduce them from older specifications.**

## Original image rule

- Only exact user-uploaded original images or images explicitly approved by the user may be used.
- No AI-generated substitutes, web images, stock images, or redrawn/recompressed source replacements.
- Every generation selects exactly one reference identity.
- The ABCDE register is `references/ABCDE-ORIGINAL-IMAGE-REGISTER.md`.
- Current status: A/B exact hashes are verified inside the 0.6.15 checkpoint archive; standalone upload-location provenance remains pending. C/D/E original user-upload bytes have been recovered from the canonical Library package and independently SHA-256/dimension verified. A complete five-image owner handoff ZIP is available in the Library: `04_意向图资产/NSS-ABCDE-ORIGINAL-REFERENCES-COMPLETE-20261212.zip` (SHA-256 recorded in the reference register). None of the five image binaries has yet been committed to GitHub.

## Current development status

- Latest documented candidate: **0.8.6-dev** (see `DEVELOPMENT-CHECKPOINT.md`).
- 0.8.6-dev source archive and wheel hashes are recorded in the checkpoint, and its manifest/ZIP checks are reported as passing by the handoff. However, the actual 0.8.6-dev source archive and wheel are **not currently present in this GitHub repository tree or the project Library inventory checked for this audit**. The source tree is not yet imported into GitHub.
- 0.8.6-dev is not visually accepted or production-approved. Its reported 120 m² diagnostics remain below the user's visual target; A concavity/compactness and adjacency remain unresolved.
- The earlier 0.8.5 geometry-only global optimizer is visually rejected and must not replace the reference-guided A/B route.
- This repository currently contains governance and audit documents, not a complete buildable application source tree.

## Mandatory roadmap and gates

Follow `governance/DEVELOPMENT-ROADMAP-AND-ACCEPTANCE-GATES.md`.
G0 is the only active gate. G1–G6 are blocked until sequential whole-stage acceptance is recorded in `governance/ACCEPTANCE-LOG.md`.

## Multi-endpoint workflow

Read `AGENTS.md`, `SYNC-PROTOCOL.md`, `TASK-BOARD.md`, `CURRENT-VERSION.json`, and `HANDOFF.md` before work. All endpoints must fetch latest main and use isolated branches/PRs. Public visibility does not grant write permission; each endpoint must verify authenticated GitHub write access. No endpoint may claim a task until it is assigned/claimed in its Issue. Do not run multiple writers on the same task or files.

## Honest status

The repository is not yet a complete software source-of-truth. G0 recovery and source import must finish before normal feature development starts. G0 read-only audit/recovery and exact ABCDE binary migration on a dedicated branch may begin; no product source-code edits or large-scale generator rewrite are authorized.
