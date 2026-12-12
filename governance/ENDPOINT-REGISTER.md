# 端点接入与同步证据

此表记录实测，不由端点名称或共享账号推断权限。当前证据截至2026-12-12；更新需PR和证据链接。

| 端点 | 读仓库 | 写分支/PR | 合并后读取 | 独立交接 | 状态 |
|---|---|---|---|---|---|
| 当前Work会话 | PASS | PASS，经GitHub连接器 | PASS，独立clone校验 | NOT VERIFIED | 证据PR #11/#12、Issue #10 |
| Codex其他会话 | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | 待该端自行登记 |
| ChatGPT其他会话 | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | 待该端自行登记 |

同一会话建多个clone只能证明仓库字节一致，不能冒充三个独立端点同步。

## 每端接入步骤

1. 读最新main，记录端点/操作者/UTC时间/完整SHA及身份校验结果。
2. 检查Issue与活跃PR，在单独接入Issue声明写入范围；写权限测试只用新分支。
3. 提交一份 `development/records/SYNC-<端点>-<日期>.md`，记录端点和基线SHA，建立PR。不得包含凭据。
4. 由集成端复核并合并；接入端fetch后证明该文件内容与合并SHA一致。
5. 用真实的任务交接验证前端释放写入权、后端接收；记录双方commit、未提交文件状态及接手确认。
6. 三端分别完成后由总工检查证据；Issue #7还需main保护验证，不能仅凭此表放行源码并行写入。

任务抢占不靠超时自动释放。负责人不可用时由集成负责人协调，产品所有者可重新指定负责人；先保存原工作，不强推覆盖。
