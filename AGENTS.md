# AGENTS.md — Natural Stone Studio

Mandatory for every human and AI contributor.

## Authority and required reading
1. Product authority: `docs/master-spec/NSS_Product_Requirements_Technical_Control_Master_V2.0.md` — read completely before planning or implementation. It overrides summaries and older V1.0/legacy documents.
2. Decision index: `DECISIONS.md`.
3. Execution gates: `governance/DEVELOPMENT-ROADMAP-AND-ACCEPTANCE-GATES.md`.
4. Reference identity: `references/ABCDE-ORIGINAL-IMAGE-REGISTER.md`.
5. Current project state: `README.md`, `DEVELOPMENT-CHECKPOINT.md`, `CURRENT-VERSION.json`, `TASK-BOARD.md`, `SYNC-PROTOCOL.md`, `governance/ACCEPTANCE-LOG.md`.
6. Read the assigned GitHub Issue and all linked PR/evidence before editing.

## Before editing
- Fetch latest main and record full commit SHA.
- Check open Issues, PRs, branches, active owners and current gate.
- Claim one Issue; create a task branch from latest main.
- Do not begin work blocked by a prior gate.
- Respect the single-writer handoff protocol.

## During and after work
- Never push directly to main, force-push, or overwrite another contributor.
- Never commit secrets, tokens, credentials or unrelated private information.
- Preserve user-provided reference images byte-for-byte; verify SHA-256 and provenance.
- Add/update tests for behavior changes and run the relevant regression suite.
- Record commands actually run and full pass/fail/unverified results.
- Update checkpoint, task board, changelog and handoff when relevant.
- Submit a PR linked to its Issue. Do not merge your own PR without explicit owner authorization.

## Truthful status
Use PASS / FAIL / NOT VERIFIED only. A report, test script, or verbal claim is not proof that a test ran. Separate geometry, visual, fabrication, drawing and production-readiness results.

## Product constraints
Follow V2.0 and DECISIONS.md. No AI-generated or network images as references. One style per generation by default. Default joint 0 mm. Each stone at least five genuine effective edges. No triangles, regular quadrilaterals, wedges, narrow slivers, four-way/cross junctions or long continuous seams. P/M/S ratios and size ranges are V2.0 controlled. Formal visual evaluation is 120 m². DXF layers/colors: `0A-景观主线` ACI 4; `OF-填充` ACI 251; `0F-铺装编号` ACI 7. Do not reintroduce seamless base-unit generation, which V2.0 explicitly cancels.

## Mandatory acceptance holds
- Follow G0–G6 in `governance/DEVELOPMENT-ROADMAP-AND-ACCEPTANCE-GATES.md`.
- Do not advance without explicit chief technical PASS recorded in `governance/ACCEPTANCE-LOG.md`; G4 also requires owner visual approval and G6 requires owner release approval.
- Developer self-test or another endpoint's approval is not chief technical acceptance.
- Until G0 passes, allow read-only audit/recovery and owner-authorized repository governance/original-asset maintenance only; no product source-code edits, source-baseline promotion or core-generator changes.
- Missing evidence is NOT VERIFIED, never PASS.

## Public repository
This repository is public. Never upload secrets, credentials, access tokens, private account data or unrelated personal information. User-approved project images may be public only within the explicit scope approved by the owner.


## 2026-12-12 仓库建设更新（当前口径）

五张原图已逐字节导入 `references/originals/`，机器清单为 `references/originals/MANIFEST.json`。旧文中“原图尚未提交”的表述是本轮前的历史状态；以此更新、HANDOFF及最终远端commit为准。唯一图像基准和逐项视觉检查见 `references/README.md` 与 `governance/VISUAL-ACCEPTANCE.md`；协同控制见 `governance/CONTROL-MANUAL.md`。G0仍未通过。治理文档/原图迁移可依用户本轮仓库建设授权集成，不代表源代码基线批准。
