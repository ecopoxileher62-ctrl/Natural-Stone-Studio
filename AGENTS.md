> Current user delegation (2026-12-13): read `governance/COST-AND-AUTONOMY.md`. It supersedes older requirements for owner approval of technical baselines/algorithms or returning to a fixed ChatGPT session. Visual/construction acceptance and extra spending still require the owner.

# AGENTS.md — Natural Stone Studio

Mandatory for every human and AI contributor.

## Current development role hierarchy (owner instruction, 2026-12-14)
- **Codex is the primary development and core technical lead** for G0, G2, G3 and subsequent core integration. Codex owns the final technical direction for the core generation algorithm, natural-stone shape synthesis, visual-critical geometry calculations and core engine changes. The owner reports Codex's calculations have so far aligned most closely with the required visual result; this is the reason for prioritizing Codex on those tasks, not a claim that formal visual acceptance has passed.
- **WorkBuddy is Codex's supporting execution endpoint**, not a competing G3 owner. Codex may delegate bounded, non-overlapping work: test harnesses/fixtures, regression/performance execution, adapters, scaffolding, routine non-core implementation, documentation, packaging and evidence collection. WorkBuddy must not independently change the selected algorithm, visual geometry strategy or engine contract. Core-impacting patches require Codex review/acceptance before integration.
- **ChatGPT owns G1 architecture and contracts** in the current assignment: application architecture, canonical domain model, geometry/topology, engine API, project workflow/persistence and QA matrix. Codex reviews the contracts before using them as frozen G2/G3 implementation interfaces.
- **Quota discipline:** Codex quota is scarce. Do not spend it on repeated scans, repetitive documentation, mechanical formatting or routine test execution that WorkBuddy/scripts can perform. Batch high-value Codex work around visual-critical calculations, core implementation and decisive technical review. Do not purchase upgrades/services without owner approval.
- One Issue/branch has one writing owner. WorkBuddy support uses separate Issues/branches and disjoint paths; Codex leads integration. If Codex quota is temporarily unavailable, WorkBuddy may continue only previously scoped low-risk support tasks and must not unilaterally re-route the core algorithm.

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
- Submit a PR linked to its Issue. Under the owner’s 2026-12-13 delegation, the development/integration endpoint may review and integrate technical changes after required evidence/checks; obey actual branch protections and record same-endpoint self-review honestly.

## Truthful status
Use PASS / FAIL / NOT VERIFIED only. A report, test script, or verbal claim is not proof that a test ran. Separate geometry, visual, fabrication, drawing and production-readiness results.

## Product constraints
Follow V2.0 and DECISIONS.md. No AI-generated or network images as references. One style per generation by default. Default joint 0 mm. Each stone at least five genuine effective edges. No triangles, regular quadrilaterals, wedges, narrow slivers, four-way/cross junctions or long continuous seams. P/M/S ratios and size ranges are V2.0 controlled. Formal visual evaluation is 120 m². DXF layers/colors: `0A-景观主线` ACI 4; `OF-填充` ACI 251; `0F-铺装编号` ACI 7. Do not reintroduce seamless base-unit generation, which V2.0 explicitly cancels.

## Mandatory acceptance holds
- Follow G0–G6 in `governance/DEVELOPMENT-ROADMAP-AND-ACCEPTANCE-GATES.md`.
- Technical gates require evidence-backed technical PASS recorded in `governance/ACCEPTANCE-LOG.md` by the current development/integration lead. The owner only performs visual and construction/use acceptance; do not ask them to approve algorithms, code or technical baselines.
- The owner’s construction/use acceptance includes hands-on trial of **all user-facing software functions and the complete operating logic/workflow**, not merely review of exported construction drawings. The development team must prepare a runnable build, representative CAD/project samples, concise step-by-step scenarios, expected visible outcomes and a function checklist covering every module in V2.0. The owner judges whether functions, sequence, controls, feedback and deliverables work for real design/construction use.
- Developers remain solely responsible for technical verification: unit/integration/regression/automated tests, geometry and data correctness, file integrity, error handling, stability, performance, security, compatibility, diagnosis and fixes. Owner trial feedback is product/use acceptance input, not a substitute for developer testing; never ask the owner to run scripts, inspect logs/source, diagnose defects or certify technical correctness.
- Codex is the primary technical lead for core generation and visual-critical changes; WorkBuddy leads only its explicitly delegated support subtasks; ChatGPT leads the G1 architecture assignment. Each endpoint records honest self-review where applicable; a bare CI pass is not complete technical acceptance. No automatic product PASS is implied.
- Until G0 passes, allow read-only audit/recovery and owner-authorized repository governance/original-asset maintenance only; no product source-code edits, source-baseline promotion or core-generator changes.
- Missing evidence is NOT VERIFIED, never PASS.

## Public repository
This repository is public. Never upload secrets, credentials, access tokens, private account data or unrelated personal information. User-approved project images may be public only within the explicit scope approved by the owner.


## 2026-12-12 仓库建设更新（当前口径）

五张原图已逐字节导入 `references/originals/`，机器清单为 `references/originals/MANIFEST.json`。旧文中“原图尚未提交”的表述是本轮前的历史状态；以此更新、HANDOFF及最终远端commit为准。唯一图像基准和逐项视觉检查见 `references/README.md` 与 `governance/VISUAL-ACCEPTANCE.md`；协同控制见 `governance/CONTROL-MANUAL.md`。G0仍未通过。治理文档/原图迁移可依用户本轮仓库建设授权集成，不代表源代码基线批准。


## 更新强制署名（用户2026-12-12新增）

所有开发端每次更新仓库内容（代码、文档、配置、测试、素材、回滚均包括）必须新增一份 `development/updates/<任务>-<端点>-<批次>.json` 署名日志。填写真实执行者名字/稳定昵称、开发端、会话或实例标识、时间及时区、任务Issue、分支、起始SHA、改动文件、摘要和实际验证。不能只写“AI”“开发端”或借用共享GitHub账号代替执行者姓名；不知道模型版本时不编造。

示例署名：ChatGPT Work / Work / REPO-03-Work-20261212；Codex端使用自己的实际名称和实例标识。多人共同更新时分别署名并列出各自修改路径；集成者/审核者在PR另行署名，不冒充原作者。

同一推送批次可共用一份日志，须覆盖该批次全部改动；追加推送须新增批次日志。最终commit/PR由PR或Issue记录关联，日志保留base SHA和分支，避免把自身最终SHA写进自身文件造成循环。合并提交关联已署名PR，无须为纯合并再制造一个只改日志的提交。

历史日志只追加、不覆盖或删除；错误用新日志纠正并引用原记录。修BUG时日志同时写问题Issue、引入问题的日志/commit（不确定则标未定位）、修复路径及验证结果。历史未署名记录不追溯编造作者，后续恢复只能说明证据来源。

CI按实际变更检查新增日志、署名必填和文件覆盖；不合格不能作为完成交付。CI不是身份认证，审核人仍须核查名字及责任范围。任何紧急修复/回滚也不豁免署名。


## 通用接续要求

每次从START-HERE.md进入；当前任务读取development/NEXT-ACTIONS.json并核查实时Issue/PR，不硬编码旧阶段。会话结束必须执行governance/CONTINUITY-PROTOCOL.md，推送可恢复检查点并填写development/SESSION-HANDOFF-TEMPLATE.md。更新阶段/源码/任务时同步BOOTSTRAP、HANDOFF、状态和任务索引；用户仍复用同一固定启动提示词。


## 全部开发成果仓库交付（用户2026-12-12新增）

所有开发成果必须以本GitHub仓库作为可获取的交付与同步位置，不能只保存在本机、聊天附件、个人网盘或其他端无权访问的位置。包括源码、脚本、配置、依赖、测试、输入样例、原始参考资产、几何/CAD输出、预览、报告、有效运行日志、失败样本、统计、构建/安装包、技术决策和交接材料。聊天中的有效要求和裁定须整理入仓库；无关聊天不用上传。

本地仅为临时克隆、运行与处理区，不是成果唯一保存位置；不得在远端保存确认前清理唯一副本。已完成成果通过任务分支/PR集成，未完成工作也持续推送可恢复检查点和draft PR。

普通文件用Git；大成果通过同一仓库的Releases或已批准LFS保存，并在仓库中保留版本、关联commit、实际获取位置、大小和SHA256清单。不得用单独外部存储、临时CI日志链接或本机路径冒充交付。LFS须验证真实对象可下载，Releases须验证附件；Git LFS指针或文件名不等于文件已同步。

交接者必须从远端核实成果可取得，署名记录中列出成果路径、版本与验证情况。同步失败或权限不足要标明缺件和恢复方式，不能声称完成。原始参考图的替换仍需用户明确批准；仓库既有凭据与隐私规则不变。
