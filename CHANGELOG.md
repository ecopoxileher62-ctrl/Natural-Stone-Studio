# Changelog

All notable repository changes are recorded here. This log distinguishes repository governance changes from software releases.

## 2026-12-12 — Repository governance bootstrap
- Added multi-agent contribution and synchronization rules.
- Added a task board for full project migration and source-baseline reconciliation.
- Added a truthful current-version pointer; no software release was created.
- Added explicit public-repository security rules.
- Source code, complete history, and original reference-image migration remain pending verification.


## 2026-12-12 — V2.0 development roadmap and acceptance gates
- Added `governance/DEVELOPMENT-ROADMAP-AND-ACCEPTANCE-GATES.md` defining Phase 0–5 and mandatory G0–G5 HOLD points.
- Added append-only `governance/ACCEPTANCE-LOG.md`; all gates currently NOT VERIFIED/BLOCKED pending evidence.
- Updated `AGENTS.md` and `TASK-BOARD.md` to require chief technical acceptance before phase advancement.
- Opened G0 baseline recovery Issue #6; no source baseline has been promoted.


## 2026-12-12 — Startup self-audit corrections
- Expanded development plan to G0–G6 and added complete V2.0 chapter traceability.
- Added DECISIONS.md and explicit open technical decisions; documented V2.0 cancellation of seamless base-unit generation.
- Reconciled CURRENT-VERSION.json and README with the 0.8.6-dev checkpoint and the fact that main still lacks application source/tests/build workflow.
- Updated three-endpoint sync rules to single-writer, Issue/branch/PR handoff; no automatic live sync is claimed.
- Opened Issue #7 for main protection, governance CI and three-endpoint smoke test. Branch protection is NOT VERIFIED (API permission denied); repository rulesets list returned empty.
- Updated G0 Issue #6 to verify the exact 0.8.6-dev source/wheel hashes and audit Issue #1 findings before any source modification.


## 2026-12-12 — ABCDE source-byte verification update
- Recovered C/D/E original user-upload images from the canonical Library ZIP; independently verified package SHA-256, ZIP integrity, image dimensions and each image SHA-256.
- Re-extracted A/B originals from the 0.6.15 checkpoint; both exact hashes match approved project identities.
- Corrected the ABCDE register and project status: all five image identities are now hash-verified in their source packages, but none of the five binaries has yet been committed to GitHub.
- Confirmed 0.8.6-dev source archive/wheel remain absent from the Library folders and GitHub tree inspected; G0 requires recovery from the original development workspace or owner upload.


## 2026-12-12 原图与协同控制补齐

A–E原始二进制、SHA清单、唯一视觉基准规程、控制手册、记录/Issue/PR模板、治理CI已添加。MIG-004原图迁移待远端干净clone复核后记PASS；G0及软件验收不变。详细证据见development/records/REPO-20261212-Work.md。


## REPO-02 — 2026-12-12

统一当前原图/main/源码候选状态；修复任务依赖；新增身份锁、治理负向测试、链接及门禁状态检查、会话起步工具、端点登记与接续指令。无产品源码、原图和总纲内容改动；不放行G0。详见Issue #13及development/records/REPO-02-Work.md。


## REPO-03 — 2026-12-12

执行者：**ChatGPT Work**；开发端：**Work**；会话/任务：**REPO-03-Work-20261212**。
所有开发端更新强制新增署名日志，记录路径范围、起始SHA、Issue与验证，CI检查新增记录和覆盖范围；旧记录只追加纠正。详见development/updates/REPO-03-Work-01.json、Issue #15。


## REPO-04 — 2026-12-12

署名：ChatGPT Work / Work / REPO-04-Work-20261212。精确0.8.6源码ZIP和wheel恢复并核验，纳入只读审计区；固定通用启动提示词、动态任务入口、无上下文接手及中断恢复协议。候选功能测试缺pytest未执行，G0未放行。Issue #17。


## REF-A-02 — 2026-12-12

署名：ChatGPT Work / Work / REF-A-02-Work-20261212。按用户明确指令将当前原始A图换为本轮上传image(10).webp，原字节保存；同步清单、固定身份锁、锁摘要、来源及交接。B–E/总纲/历史恢复包不变；旧A退役，旧学习与路由不自动适用于新A。Issue #19。


## REF-B-02 — 2026-12-12

署名ChatGPT Work / Work / REF-B-02-Work-20261212。按用户新上传图替换当前B原字节，同步清单、身份锁、校验器摘要、来源、预览、状态和交接。当前A及C–E/总纲/历史恢复包不变，旧B仅历史，新B学习与路由未验证。Issue #21。


## REPO-05 — 2026-12-12

署名ChatGPT Work / Work / REPO-05-Work-20261212。按用户要求更新固定通用提示词：所有开发成果保存到仓库，普通文件Git、大文件同仓库Releases或已批准LFS；本地仅临时工作区。同步控制/存储/交接/PR模板，要求成果位置、哈希与远端获取验证。Issue #23。

## 2026-12-12 G0-CX 审计更新

Codex / Codex Cloud / G0-CX-297682a3，#5 只读审计（关联 #1、#6）。两环境各 50/51 通过，历史 A 几何摘要 FAIL；另复现 CLI 检查函数 style_id 未定义。当前 A-r2、B-r2 无内置匹配，未审批被拒。G0 NOT VERIFIED，未修产品。

此前缺 pytest 为旧环境记录。先查看 #5 最新交接、PR 和[审计证据](development/records/G0-CX/README.md)，再执行 `bash development/records/G0-CX/run.sh` 复现失败。历史原包比较仍依赖 #3。


## 2026-12-12 固定环境追加验证

Codex / Codex Cloud / G0-CX-verified-20261212，#5 / PR #25。NumPy 2.2.6 固定审计环境重点51项及追加入口/形态测试通过，详见 development/records/G0-CX-verified。旧失败记录保留，CLI 未定义 style_id 独立异常未修复。G0未放行，下一步 #6 总工复核恢复与复用边界。


## 2026-12-12 固定环境追加验证

Codex / Codex Cloud / G0-CX-verified-20261212，#5 / #6 / PR #25。固定 NumPy 2.2.6，其他依赖沿用 G0-CX/requirements.txt。['============================= 51 passed in 12.29s ==============================', '============================== 13 passed in 1.00s ==============================']。实际日志本目录，恢复原包未改。CLI 的 _inspect_candidate 引用未定义 style_id 仍未修复，完整CLI生成未验收。建议放行后显式传递解析身份，修改两调用点并回归40块边界。G0仍 NOT VERIFIED。下一步 #6 复核恢复检查点及复用边界，#3历史原件和#7真实多端保护仍缺证据。写入权释放、最终提交及远端获取见#5。回滚通过新署名更正。 证据 development/records/G0-CX-verified。


## CLI-FIX 隔离候选修复

Codex / CLI-FIX-20261212，#5/#1，PR #25。显式传递检查风格参数，tools/prepare_candidate.py 可从原包建立修复候选；补丁和实际测试见 development/records/CLI-FIX。未晋升活动引擎。下一步复核完整CLI当前图生成。

## 用户功能与使用验收范围（#28）

Codex 明确第二类验收包含全部软件功能与操作逻辑，更新开发规则和通用提示词。未改产品要求或实现。
