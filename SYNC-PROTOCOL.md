> 2026-12-13权限更新：当前开发端可承担技术负责人/集成者，不依赖固定ChatGPT旧会话，也不要求用户审批源码/算法/基线。质量证据与实际分支保护仍有效。成本及用户两类验收见governance/COST-AND-AUTONOMY.md。

# Multi-agent GitHub Sync Protocol

Repository: `ecopoxileher62-ctrl/Natural-Stone-Studio` (public). GitHub is the single source of truth for active code, issues, PRs, decisions, and task state. The Library is a separate archive, not a Git remote.

## Three endpoint roles — owner-directed hierarchy (2026-12-14)

- **Codex: primary development and core technical lead.** Owns G0, G2 and G3 core-engine development, visual-critical algorithms/geometry, and subsequent core integration. Codex has produced calculations the owner considers closest to the required visual style; therefore Codex is prioritized for visual-critical computation and core algorithm decisions.
- **WorkBuddy: supporting execution endpoint to Codex.** Performs Codex-delegated, bounded, non-overlapping support tasks such as test harnesses/fixtures, regression/performance runs, adapters, scaffolding, routine non-core coding, documentation, packaging and evidence collection. WorkBuddy does not independently select/replace the core algorithm, alter visual shape synthesis strategy or redefine the engine API. Codex reviews and accepts any core-impacting patch before integration.
- **ChatGPT conversation: G1 architecture owner.** Defines the product/application architecture, domain model, geometry/topology and engine contracts, persistence/workflow and QA matrix; aligns the contract with Codex before G2/G3 implementation.
- **Owner:** visual acceptance and complete user-facing software/function/workflow use acceptance; no code or technical debugging.

Codex quota is scarce. Reserve Codex for visual-critical calculations, core algorithm implementation and decisive technical review. Delegate repetitive documentation, mechanical scans, test execution, fixture preparation and routine non-core work to WorkBuddy/scripts. Batch Codex tasks and avoid duplicate research or unnecessary multi-agent runs. Do not incur paid upgrades/services without owner approval.

Roles may change only by a new explicit owner instruction. No automatic shared live workspace or instant notification exists; all endpoints synchronize through GitHub. WorkBuddy support work must use a separate Issue/branch and non-overlapping paths; one Issue/branch has one writing owner. If Codex quota is temporarily unavailable, WorkBuddy may continue already-scoped support tasks but must not independently change the core algorithm or visual direction.

## Mandatory session start

1. Fetch latest `main`; record full commit SHA and timestamp.
2. Read in this order: `README.md`, complete V2.0 master spec, `AGENTS.md`, `DECISIONS.md`, `DEVELOPMENT-CHECKPOINT.md`, `CURRENT-VERSION.json`, `TASK-BOARD.md`, `SYNC-PROTOCOL.md`, `governance/DEVELOPMENT-ROADMAP-AND-ACCEPTANCE-GATES.md`, `governance/ACCEPTANCE-LOG.md`, and the assigned Issue/PR.
3. Check open Issues, PRs, branches, active owners and recent main commits.
4. Confirm the current GATE is explicitly open. If status is HOLD/BLOCKED/NOT VERIFIED, do not start out-of-scope implementation.
5. Record the base SHA, assigned owner, task scope and paths in the Issue.

## Single-writer / task isolation

- One Issue has one named writing owner at a time.
- Other endpoints may review/read or work on a separate non-overlapping Issue and branch.
- Never have two endpoints edit the same core file or branch concurrently.
- If a task owner changes between Codex, WorkBuddy or ChatGPT, the outgoing owner must first commit/push or package its exact work, update Issue with commit SHA and uncommitted-file status, then explicitly hand over. WorkBuddy's delegated support role does not transfer Codex's core technical ownership.
- A new endpoint must fetch the latest branch and inspect the diff before editing.
- The Library is not a lock service. Use the Issue owner/branch as the coordination lock.

## Branch and PR rules

- One task = one feature branch from latest main.
- Never push directly to main; never force-push; never reset/overwrite another endpoint's work.
- PR must link its Issue, include base SHA, exact changed files, test commands/results, raw evidence, known limitations and rollback.
- Governance and source-code changes should not be mixed in one PR unless necessary.
- Do not merge until required review/checks pass and the applicable gate is open.
- After merge, all endpoints fetch main again and record the new SHA before continuing.

## Notifications and freshness

GitHub Watch/Issue/PR notifications are reminders only. They do not prove another endpoint has synchronized. Every endpoint must check main SHA at session start and immediately before submitting a PR. If the SHA changed, fetch and review the new commits before continuing.

## Conflict and failure protocol

If a file changed unexpectedly, the base SHA moved, a task overlaps, or source-of-truth files conflict:
1. Stop writes to affected paths.
2. Preserve local changes on the task branch.
3. Report both SHAs, paths, diffs and tests.
4. Ask the integration owner to decide the merge order.
5. Never resolve conflicts by deleting unknown work or choosing the newest version number.

## Current restricted mode

Until G0 is passed:
- Allowed: read-only history/source inventory, hashes, source-tree comparisons, test reproduction in isolated copies, original-image provenance recovery, baseline proposal.
- Not allowed: product source-code edits, large-scale source rewrite, core algorithm replacement, baseline promotion, changing hard product constraints, visual sign-off, or starting G1–G6 implementation.
- G0's active Issue #6 is the sole source-baseline task. Issue #1's P0 generator findings must be audited as part of G0; do not run duplicate independent fixes.


## Single-writer coordination and G0 freeze
- GitHub does not provide an atomic project-wide developer lock through this protocol. Treat the Issue claim/assignee plus an explicit comment as a human coordination lock, not a technical mutex.
- Only one endpoint may be the active writer for a given Issue and overlapping source paths. Other endpoints must remain read-only for that Issue until the owner releases the task.
- Different endpoints may work in parallel only on separate, explicitly assigned Issues with non-overlapping files and dependencies. All integration still occurs by PR review.
- Before claiming a task, post: endpoint name, operator, branch name, base commit SHA, intended paths, and expected handoff time. On completion, post candidate commit SHA and release the task.
- If a lock owner is unavailable, do not assume the lock expired. Ask the project owner to explicitly reassign it.
- Current product gate remains evidence-based. Technical baseline approval is now delegated to the current development/integration lead; G0 still needs actual PASS before dependent implementation.
- Public repository visibility is read access only. Every endpoint must independently confirm authenticated write access; never test write access by committing directly to main.
- If an endpoint cannot access the project Library or exact original source files, it must report the missing artifact and stop rather than reconstructing it from summaries.



## 端点实测及分工

实际权限/同步状态以governance/ENDPOINT-REGISTER.md为准，同端多个clone不等于多端通过。开始工作前可运行python3 tools/session_start.py --fetch，输出最新main SHA、本地修改和治理检查结果（只读，不切分支）。工具不替代Issue/PR人工检查，不获取凭据。

共享控制文件由集成负责人串行整理；各端优先写独立development/records任务记录。CI检查属于辅助防线，不是不可绕过的权限系统；修改身份锁、总纲、检查器、工作流或批准记录必须在PR显著列出并由总工复核，参考图和产品范围变更另须用户批准。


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
