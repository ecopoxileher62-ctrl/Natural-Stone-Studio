# APP-01 认领与路径隔离记录（Issue #62）

- 执行者：WorkBuddy APP-01 执行实例（稳定昵称 `WorkBuddy-APP-01-Desk`，用户侧项目协作端）
- 开发端 / 实例：WorkBuddy / 会话实例 `user-55a450be-d2ce-4052-beef-9ab699e50caa`（工作区：碎拼开发工作）
- 起始 SHA（最新 main，PR #60 合并后）：`260e1203e338d7c08b46dbf0266ff9d30426854b`
- 分支：`app/APP-01-a1-a2`，由上述 main 切出；远端可恢复检查点已推送
- 允许修改路径：`application/**`、`tests/application/**`、`development/records/APP-01/**`、`development/updates/APP-01-*.json`
- 不修改：Codex G2/G3 核心路径、`architecture/G1/**` 冻结契约、`references/originals/**`、既有生产源码、`main`。`PROJECT-STATE.parallel_product_writes_allowed=false` 的正式产品并行源码写入 HOLD 继续有效。
- 本批范围：A1 桌面壳/项目持久化/恢复/版本与撤销重做；A2 CAD 导入预览与原始边界保护、意向图库、荒料加工参数；Engine Port v1.0 明确标记 Mock。
- 不重复 G0/G1 验收，不恢复 0.8.6-dev 路线；与 Codex #61 路径不重叠。

## GitHub 认领写入结果

GitHub 连接器对 Issue #62 评论接口返回 `403 Resource not accessible by integration`（2026-12-15，只读权限）；因此认领记录以本文件、署名日志、分支推送和关联 PR 为准。若写权限恢复，可据此同步 Issue 评论；在此之前不声称 Issue 评论已写入。
