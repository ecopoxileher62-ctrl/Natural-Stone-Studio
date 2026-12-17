> 用户2026-12-13最新分工：技术由开发端自主判断，用户只验收视觉和施工功能。额度/积分优先节约，新增支出先同意。详见[成本与自治规则](governance/COST-AND-AUTONOMY.md)。

> **新开发端唯一入口：[START-HERE.md](START-HERE.md)。固定提示词不写死版本/阶段；执行端自行读取最新日志、任务和交接。**

# Natural Stone Studio

天然毛石碎拼铺装设计与施工图软件。GitHub是多开发端共同使用的代码、任务、决策、验收和交接事实源。

**当前阶段：G0/G1 已通过，G2 核心及桌面真实诊断接入已验证。** [运行候选及操作说明](application/README.md) · [实际 CAD/项目及证据](development/records/G2-CHATGPT/G2-CLOSE-APP.md)。正式生产尚未通过，G3未放行；不等于可施工或发布版本。0.8.6-dev仅为历史归档。

## 开发必读

| 文件 | 用途 |
|---|---|
| [完整总纲V2.0](docs/master-spec/NSS_Product_Requirements_Technical_Control_Master_V2.0.md) | 最高产品依据，必须完整阅读 |
| [控制手册](governance/CONTROL-MANUAL.md) | 多端权限、变更、风险与验收 |
| [AGENTS](AGENTS.md) / [协同协议](SYNC-PROTOCOL.md) | 每端开始、执行、提交、交接流程 |
| [原始A–E图](references/README.md) | 当前唯一图像基准及原始文件入口 |
| [视觉验收规程](governance/VISUAL-ACCEPTANCE.md) | 形态、咬合、级配、线缝、边界逐项检查 |
| [开发路线与关卡](governance/DEVELOPMENT-ROADMAP-AND-ACCEPTANCE-GATES.md) | G0–G6，关键节点整体验收后再继续 |
| [当前交接](HANDOFF.md) / [任务板](TASK-BOARD.md) / [状态](CURRENT-VERSION.json) | 当前阻塞与下一步 |
| [决策](DECISIONS.md) / [验收日志](governance/ACCEPTANCE-LOG.md) / [更新日志](CHANGELOG.md) | 已裁定事项和可追踪记录 |
| [开发记录模板](development/RECORD-TEMPLATE.md) | 每端提交可复现证据 |

## 视觉与产品硬约束

当前视觉开发与验收只认用户原始A、B、C、D、E。五图已按原始字节纳入 `references/originals/`；身份、大小、尺寸、SHA-256见清单。一次生成绑定一张，不混合平均。禁止生成/网络/描绘/压缩副本替代；真实软件输出必须直接与相应原图对照。

必须比较砖块形态、凸凹咬合、邻接、线型、方向、大小分布和空间节奏，避免卵石、气泡、机械蜂窝、波纹锯齿。正式视觉面积120 m²；70–80%以上目标由用户认可，机器分数不能冒充视觉通过。

每块≥5条真实有效边，包括边界板；禁止假折点、三角、规则四边、楔形、碎片、四岔、十字及贯通缝。默认缝宽0 mm。P/M/S面积目标35/50/15%，允许30–40/45–55/10–20%，生成阶段控制，不能改标签凑数。重叠尺寸档的正式分类不得猜测。

支持任意合法CAD边界、孔洞、多区域、生成期荒料约束、人工调整、编号、大样及统计。共享缝唯一；DXF图层 `0A-景观主线` 色4、`OF-填充` 色251、`0F-铺装编号` 色7，每根相邻分缝为独立PL、区域可闭合填充。V2.0已取消基础单元生成/拼接/重复/导出。

## 同步与检查

各端开始及提交前fetch最新main并记录完整SHA，一个Issue一个写入负责人、一个任务分支；经PR复核集成。所有更新须推送并留下记录，本地完成不等于已同步。常规工作在放行阶段自主完成；关键架构、算法、质量门和阶段整体验收由总工裁定，视觉与正式发布保留用户批准权。

执行 `python3 tools/verify_governance.py` 检查五图及治理文件。治理CI只验证这些项目，不代表应用构建或视觉通过。main分支保护及三端独立读写/交接实测仍由Issue #7跟踪；不能声称已经自动实时同步。

带日期历史报告保留原始审计结论；当前状态以HANDOFF、CURRENT-VERSION及新的验收记录为准。

新开发端可直接使用 [接续指令](START-HERE.md)；先完成 [端点接入记录](governance/ENDPOINT-REGISTER.md)。
