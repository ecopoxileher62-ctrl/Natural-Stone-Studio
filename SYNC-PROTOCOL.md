# Multi-agent GitHub Sync Protocol

Repository: `ecopoxileher62-ctrl/Natural-Stone-Studio` (public). GitHub is the single source of truth for active code, issues, PRs, decisions, and task state. The Library is a separate archive, not a Git remote.

## Three endpoint roles

- ChatGPT conversation: chief technical lead, requirements clarification, architecture decisions, evidence review and whole-stage acceptance.
- Codex: code execution and repository changes within its assigned Issue/branch.
- ChatGPT Work: multi-step implementation, repository/file analysis and coordination within its assigned Issue/branch.

Roles can rotate, but there is no automatic shared live workspace or guaranteed instant notification. All endpoints must synchronize explicitly through GitHub.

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
- If the owner changes from Codex to Work or ChatGPT, the outgoing owner must first commit/push or package its exact work, update Issue with commit SHA and uncommitted-file status, then explicitly hand over.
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
- Current authorization: G0 read-only recovery/audit only. No large-scale generator implementation or G1 work until G0 PASS and owner baseline approval.
- Public repository visibility is read access only. Every endpoint must independently confirm authenticated write access; never test write access by committing directly to main.
- If an endpoint cannot access the project Library or exact original source files, it must report the missing artifact and stop rather than reconstructing it from summaries.


## 2026-12-12 仓库建设更新（当前口径）

五张原图已逐字节导入 `references/originals/`，机器清单为 `references/originals/MANIFEST.json`。旧文中“原图尚未提交”的表述是本轮前的历史状态；以此更新、HANDOFF及最终远端commit为准。唯一图像基准和逐项视觉检查见 `references/README.md` 与 `governance/VISUAL-ACCEPTANCE.md`；协同控制见 `governance/CONTROL-MANUAL.md`。G0仍未通过。治理文档/原图迁移可依用户本轮仓库建设授权集成，不代表源代码基线批准。
