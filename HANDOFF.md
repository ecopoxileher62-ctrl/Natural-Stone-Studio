# 当前交接入口

日期：2026-12-12。当前仅开放G0恢复核验；不放行G1–G6。

## 已落实

完整V2.0、开发路线和关卡、控制手册、协同协议、任务板、变更日志、记录模板、PR/Issue模板、视觉验收规程及原始A–E二进制均已在main。各端必须重新fetch，不能继续凭旧聊天。

入口：`governance/CONTROL-MANUAL.md`；图像入口：`references/README.md`；验收：`governance/VISUAL-ACCEPTANCE.md`。运行 `python3 tools/verify_governance.py`。

五张原图字节已与登记哈希匹配。A/B来自已批准哈希对应的历史包，独立原上传位置链仍沿用登记中的未核验说明。原图入库不等于生成器视觉合格。

## 下一端的具体任务

1. 按AGENTS及SYNC读取所有依据，记录最新main SHA与Issue负责人。
2. Issue #6统筹G0：找回精确0.8.6源码与wheel，独立校验manifest、CRC、哈希及源码一致性；source-import分支6d280abe已核实只有3份文档，没有实际源码；不要以分支名称推断导入完成。
3. Issue #7核验main保护、治理CI及三端独立权限/同步；治理CI通过不代表软件可运行。
4. 原图已经入库，各端clone后重算五图哈希；不得重新搜索替代参考图。
5. G0提交唯一基线建议、复用/替换矩阵、回滚和复现证据，由总工整体验收并保留用户基线批准权。

## 未放行项

精确源码、应用构建/运行、视觉、加工、DXF及整套软件均未在本轮通过验收。禁止依靠机器相似度冒充用户视觉批准。不得开发总纲已取消的基础单元功能。

本轮无产品源码改动。完整审计证据见 `development/records/REPO-20261212-Work.md`。历史报告带日期保留，仅作历史快照；当前状态以本文件及CURRENT-VERSION为准。


## REPO-02接续

接续指令见START-HERE.md；接入实测见governance/ENDPOINT-REGISTER.md；main保护验证见governance/BRANCH-PROTECTION-VERIFICATION.md。CURRENT-VERSION为候选版本信息，governance/PROJECT-STATE.json为门禁证据状态；不一致时检查失败，不许自行放行。其他端点无需重传五张已锁定原图。
