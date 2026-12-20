# G4-16 · WorkBuddy 接手登记

时间：2026-12-20 22:50 UTC+08:00。端点：WorkBuddy Windows。实例：user-80593722-a94b-49c4-964b-e43f9cda42df。关联 Issue #95 / #100，草稿 PR #102。

## 远端核对（以 GitHub 最新证据为准）

- PR #102：open / draft，base=main `258da1a95f5b60712d39a9b2f055a016803da173`，head=`workbuddy/g4-stock-size-seam-20261219` @ `b0da2862b8ee6934792a3a24a20500a21600c30e`，与交接指定提交一致。
- 已读：默认分支 START-HERE.md、governance/COST-AND-AUTONOMY.md、governance/PROJECT-STATE.json、CURRENT-VERSION.json、governance/ACCEPTANCE-LOG.md；PR 分支 development/records/G4-CODEX/G4-15/ 的 HANDOFF.md、MATRIX.md、README.md。
- 写入权：G4-15 HANDOFF.md 明确「提交同步后 Codex 释放源码写入权」；PROJECT-STATE 为单写（parallel_product_writes_allowed=false）。据此登记本端单写接手，保留 Codex 及其他端已有提交，不改写其工作。

## 接手范围与顺序

路径范围：research/g2_chatgpt/ 下布局/选形/分缝相关源码，development/records/G4-WORKBUDDY/ 新增证据，development/updates/ 署名日志；不触碰冻结 G0/G1/APP、ABCDE 原图与质量门。

顺序：① B 900×600 窄板/有效边修复；② A 风格剩余新增分缝；③ 荒料利用率与大小分布前后对照。每批源码、输入、结果、失败样本与署名日志推回本分支并核实远端。

## 权限实测

- GitHub 连接器只读：Issue 评论与 git tree 写 API 均返回 403（integration 无写权限），重新授权账号无效。
- 本地 git credential manager 推送权限正常（dry-run 通过）；本登记经本地 git 通道推送并核实远端。

## 边界

G5 继续暂停，不发试用包。历史偏差或局部诊断通过不作整体放行。技术结果以真实 Windows 生成与 DXF 回读为准，程序未运行明确写 NOT VERIFIED。
