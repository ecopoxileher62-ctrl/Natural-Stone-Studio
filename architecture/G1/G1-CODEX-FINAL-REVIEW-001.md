# G1 最终集中技术审查

审查 PR #45，基线 e4db73e72841927387ea39af27046e09f855a998。该提交的 [Governance integrity](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49234760129) 为 PASS。复用 CI，未重跑。以下结论区分契约与运行验收。

| 审查项 | 状态 | 证据和边界 |
|---|---|---|
| Engine Port | FAIL | 生成及其余 11 个操作均有 payload 和 transport 契约。异步关联在本次用文档澄清。生成结果虽带 request_sha256，验证器未校验其值，接口也未给出共同计算规则。 |
| CAD 边界与拓扑 | FAIL | ID、闭环、共享缝反向引用和单一邻接有验证。生成请求只带采样环，结果 BoundarySegment 没有结构化源实体及参数区间绑定，无法通过契约证明原生弧线和样条上的同一段。当前总面积校验也不能证明没有等面积的漏铺和越界。 |
| 天然形态 | NOT VERIFIED | 硬约束和 QA 已要求真实边、禁止几何缺陷及原图相似度。真实生成、近四岔和贯通缝的检测证据待 G2/G3。 |
| 容差 | PASS | 契约记录策略 ID、版本、状态、有效数值并回验绑定，生产需 approved。生产数值及尺度适用性 NOT VERIFIED。 |
| 意向图与风格 | PASS | 契约支持单图学习、SHA 固定原图、独立可复用档案和项目快照。任意用户图的导入成功率、风格迁移与非描摹效果 NOT VERIFIED。 |
| 施工与原料 | NOT VERIFIED | 多料规格、单块旋转实轮廓验算、3D、整批排样各有接口，另有编号统计、围边及独立交付门。1200×600 mm 外切验算、净料和目标 CAD 单线共享缝、闭环及图层需要真实夹具证据。 |
| 完整使用流程 | NOT VERIFIED | 工作流与项目包覆盖 CAD 和参考图导入到导出、保存恢复，定义后台任务、过期结果、原子保存及恢复。端到端实际操作待验证，开发端承担技术自检，用户验收视觉和实际使用。 |
| 多端协作 | PASS | Codex 主导 G0/G2/G3 和核心集成，ChatGPT 负责 G1 及技术审查，WorkBuddy 按授权协作。单分支写入责任、GitHub 交付和署名日志已明确。 |

## 实质问题与最小修复

- **C｜CAD 原生曲线交接。** 保留现有采样环及拓扑，不改算法路线。由 G1 为输入环建立源资产、实体标识及有向参数区间映射，结果 BoundarySegment 必须引用对应区间。以线弧、样条和孔洞固定件验证完整覆盖、重叠、越界、接缝端点以及目标 CAD 回读。引擎内部已有诊断实现不能替代跨端契约。
- **B｜请求与结果绑定。** 规定 request_sha256 使用的字节或规范化序列和计算边界，接收端比对项目 ID、项目和边界修订及原请求摘要。增加同修订不同项目或同修订篡改请求摘要的负例。需与 G1 共同确定哈希规则，避免各端各算一套。
- **B｜异步终态关联。** ENGINE-API 已明确按 request_id 查找已登记任务、校验出现的 job_id，并区分取消请求自身确认与目标任务终态。沿用现有消息格式。
- **A｜审计文档中的 CI 编号是历史快照。** 本次采用基线实际运行记录。

## 放行与交接

- **G1 正式放行 — NOT VERIFIED。** 上述 C/B 项及 G0 依赖门仍需证据。PR 保持草稿。
- **G2/G3 — NOT VERIFIED。** 可继续 Codex 主导的 G2 隔离诊断、固定样本与数学验证。正式 G3 契约接入待修订和 G0/G1 门完成，再按路线图进入。
- **WorkBuddy 应用层 — NOT VERIFIED。** 可授权独立分支的夹具、CAD 回读和模拟适配验证。正式应用层并行开发待 G0/G1 门完成并冻结 Engine Port，按路径划分授权。
- **最少后续工作。** G1 收口来源映射与请求绑定，Codex 用固定件给出几何、容差和原料证据，再核对 G0/G1 后决定正式推进。正式 120 m² 仍按既定前置门执行。


## 2026-12-15 remediation addendum
The original Codex review remains the historical finding record. After G0 closure (PR #58, 11/11 criteria PASS), the G1 candidate based on current main addresses the two FAIL items: (1) complete source entity/span/part and per-ring directed parameter provenance with transform/chord-error identity and result segment mapping; (2) RFC 8785 JCS SHA-256 request digest echoed across the asynchronous lifecycle and verified against the immutable registered request plus project/boundary/style/tolerance fields. This is a remediation candidate; fresh CI and a focused review remain prerequisites to formal G1 PASS. No full G1 re-review is requested.
