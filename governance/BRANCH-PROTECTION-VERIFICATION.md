# main保护验证清单

当前：PASS（2026-12-13，同端自审 + 实际拒绝测试）。证据：development/records/GOV-PROTECT-Work.md、Issue #7 评论 7656149089。

## 实测配置

仓库：ecopoxileher62-ctrl/Natural-Stone-Studio，受保护分支：main。
2026-12-13 01:06 (+08:00) 通过 GitHub REST `PUT /repos/ecopoxileher62-ctrl/Natural-Stone-Studio/branches/main/protection` 配置，随后 `GET` 复核：

| 规则 | 生效值 |
|---|---|
| required_status_checks | contexts=["governance"]，strict=true（app_id 15368） |
| enforce_admins | true |
| required_pull_request_reviews | required_approving_review_count=0，dismiss_stale_reviews=true，require_code_owner_reviews=false |
| allow_force_pushes | false |
| allow_deletions | false |
| required_conversation_resolution | true |
| restrictions | 无（个人仓库不接受 users/teams 限制，API 返回 422 后按无限制配置） |

配置前状态：`GET /branches/main/protection` 返回 404 `Branch not protected`（本账号权限 admin/push/pull 均为 true）。

## 真实拒绝测试

在独立克隆 `_verify_clone2`（main 21be0295a3e3227d4b4c3fceb87dac62fd5ba39d）创建临时分支 `probe/protection-test` 并提交探针文件后直接推送 main：

```
remote: error: GH006: Protected branch update failed for refs/heads/main.
remote: - Changes must be made through a pull request.
remote: - Required status check "governance" is expected.
 ! [remote rejected] probe/protection-test -> main (protected branch hook declined)
```

推送被拒后 `git ls-remote origin main` 仍为 21be0295a3e3227d4b4c3fceb87dac62fd5ba39d，main 未被写入。探针分支因整次推送被拒而未在远端创建，无需清理。

## 评审人数为 0 的说明

用户 2026-12-13 已把算法、架构、技术基线、内部关卡审查责任交给当前开发/集成端（governance/COST-AND-AUTONOMY.md）。仓库目前只有一个活跃端点，没有独立第二评审账号，因此不设置无法完成的审批人数来假装保障。已强制落实的部分是：必须经 PR、必须通过 governance 检查、管理员同样受限、禁止强推与删除、需解决对话。出现第二个独立端点后，应把 required_approving_review_count 调整为 1 并记录变更。

## 未覆盖项

- 临时分支测试不能完全证明 main 权限；本次已同时用 API 读取 main 实际生效配置，并核对被拒推送的原始输出。
- 分支保护是仓库设置而非 Git 文件；本文件保存配置项、获取时间与原始响应摘要，供下一端复核。
- 三端独立接入（Issue #7 剩余项）仍 NOT VERIFIED：同一端点的两份克隆不算多端通过。
