# G1 正式技术验收与放行 — 2026-12-15

执行及技术审查：ChatGPT / ChatGPT conversation；同端自审，非 WorkBuddy 或 Codex 新一轮独立复核。授权依据：2026-12-13 用户技术自治与省额度规则（governance/COST-AND-AUTONOMY.md）。该规则允许当前集成端证据支持的同端自审；此前计划中的额外 WorkBuddy 定点复核由本次同端实际整改与复核替代，未宣称其已执行。原 Codex PR #45 审查及全部历史记录保留。

## 候选及证据
- G0：用户明确确认完成；main 4660d185e5ed457528ab3c73864002ec75e90b8e 包含 PR #58 G0 11/11 收尾和 PR #59 用户残项裁定，Issue #6 已关闭。五风格候选引擎为后续技术研究主线，0.8.6-dev 仅归档，不重复恢复，不宣称正式产品源码或安装包已经集成。
- G1 审查候选：8f2042a69ea79778ce1625993577fe9bb18850ad；PR #60。
- [CI 49515298081](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49515298081)：PASS，G1 validator、治理与恢复检查、29 项治理测试、署名校验均通过。前次语义加固 [CI 49514994728](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49514994728) 通过。治理 workflow 当前仅 pull_request / workflow_dispatch，未宣称不存在的 push run。
- 审查新增发现并修复：validate_boundary 与 generate 采用同一原生来源结构；请求 JCS 摘要及登记结果比对；异步终态 job_id 缺失/错配拒绝；映射区域和直线参数端点验证；Shapely 独立覆盖、漏铺、越界、重叠验证而非仅面积和；G0 请求/生效 seed、固定恢复策略及失败尝试追溯。正反例在 tools/validate_g1_schemas.py 及 fixtures。未修改引擎核心、原图、冻结样板、总纲或已有硬门。
- 早期 Codex FAIL C/B 已在 G1 契约层闭合；所有六模块及 §§8–14 有数据模型、模块边界、接口、工作流、持久化/失效、QA、施工交付和后续证据要求。G1 只验架构和交换契约，不验实装引擎。

## G1 关卡裁定
**PASS — 产品技术架构及 Engine Port v1.0 契约，限本阶段。** 本记录及状态更新通过 PR #60 最新头 CI 并合并 main 后生效。后续接口破坏性改动必须版本化、说明迁移和回归；不另建一套引擎 API。

## 下游明确保留
- G2/G3：生产容差及有效边算法、曲率/边界/形态约束、真实多边界生成及原生弧线/样条回算、批准的原料与完整算法证据；实际运行尚 NOT VERIFIED。
- G4：ABCDE 当前小样锁定批准不得冒充正式 120 m² 各风格最终视觉通过。用户最新 80–90% 方向作为目标，V2.0 的正式数字修订需走控制流程。
- G5：真实厂家材料、2D/3D/排样、编辑、编号、大样、统计、交付及实际 CAD 回读。历史 1170×570 非厂家默认；#59 保留既有 9 边视觉样本，不改变新生产 5–8 门及≥5硬门，不回退掰弯、不隐藏异常。
- G6：真实 Windows 安装、完整应用集成与用户试用未通过；端点同步、正式可安装应用源码基线 NOT VERIFIED。parallel_product_writes_allowed 保持 false；分支保护不绕过。

## 放行与交接
- G2 独立数学研究及最小原型：Codex 主责，Issue #61。G3 大规模核心实现仍需 G2 PASS。
- WorkBuddy：Issue #62，G1 契约驱动的独立应用原型/界面/服务及夹具准备，独立路径、Mock 明示、不写核心、不把 Mock 当生产。实际产品源码写入必须满足治理前置并与 Codex 逐项隔离协调；尚未放行普通并行产品写入。真实引擎联调随后按 G2/G3/G5/G6 验证。
- 用户只验真实视觉以及完整功能、使用逻辑、施工交付。技术验证由开发端自负；额度按既有授权，不启用付费资源。
