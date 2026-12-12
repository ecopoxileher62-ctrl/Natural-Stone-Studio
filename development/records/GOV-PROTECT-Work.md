# GOV-PROTECT / main 分支保护配置与实测

执行者：WorkBuddy
开发端：WorkBuddy Windows
会话标识：NSS-WB-20261213-0047
任务：Issue #7 main 保护（仓库设置）+ 状态与交接同步
分支：governance/protection-evidence
基线 SHA：21be0295a3e3227d4b4c3fceb87dac62fd5ba39d

## 背景

Issue #7 记录 main 保护此前因连接器权限返回 403 而 NOT VERIFIED。本轮确认本账号具备 admin 权限（permissions: admin/push/pull 均为 true），`GET /branches/main/protection` 返回 404 `Branch not protected`，说明保护确实未开启，可直接配置并实测。

## 配置内容（2026-12-13 01:06 +08:00）

`PUT /repos/ecopoxileher62-ctrl/Natural-Stone-Studio/branches/main/protection`：

| 规则 | 值 |
|---|---|
| required_status_checks | ["governance"]，strict=true（app_id 15368） |
| enforce_admins | true |
| required_pull_request_reviews | required_approving_review_count=0，dismiss_stale_reviews=true |
| allow_force_pushes / allow_deletions | false / false |
| required_conversation_resolution | true |
| restrictions | 无（个人仓库不接受 users/teams 限制，首次请求返回 422 后按无限制配置） |

首次请求因携带 `bypass_pull_request_allowances` 被拒（422 Only organization repositories...），去掉该项后成功。

## 真实拒绝测试

独立克隆 `_verify_clone2`（main 21be0295a3e3227d4b4c3fceb87dac62fd5ba39d）建临时分支并提交探针文件后直接推送 main：

```
remote: error: GH006: Protected branch update failed for refs/heads/main.
remote: - Changes must be made through a pull request.
remote: - Required status check "governance" is expected.
 ! [remote rejected] probe/protection-test -> main (protected branch hook declined)
```

推送被拒后 `git ls-remote origin main` 仍为 21be0295a3e3227d4b4c3fceb87dac62fd5ba39d；探针分支因整次推送被拒而未在远端产生。

## 评审人数说明

required_approving_review_count 设为 0：用户 2026-12-13 已把技术审查与内部关卡责任交给当前开发/集成端；仓库当前只有一个活跃端点，没有独立第二评审账号，设置无法完成的审批人数等于假装保障。已强制落实的是"必须经 PR + 必须通过 governance 检查 + 管理员同受约束 + 禁强推/禁删除 + 需解决对话"。第二端点接入后应把该值调整为 1 并记录。

## 同步改动

- `governance/BRANCH-PROTECTION-VERIFICATION.md`：由 NOT VERIFIED 改为 PASS，保存配置项、时间与原始响应摘要。
- `governance/PROJECT-STATE.json`：`readiness.branch_protection` → PASS，证据指向该文件。
- `TASK-BOARD.md`：MIG-006 更新为"main 保护已实测 PASS；三端独立接入仍未验证"。
- `HANDOFF.md`、`CHANGELOG.md`：记录本轮状态与下一端影响。

## 状态与回滚

main 保护：PASS（同端自审 + 真实拒绝测试）。三端独立接入、源码基线、视觉、加工、施工图仍 NOT VERIFIED。回滚：删除仓库保护设置并 revert 本 PR。分支保护属仓库设置，仓库内保存版本与获取时间以便下一端复核。
