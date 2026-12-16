# G2 范围重置、基线缺口矩阵与执行计划
日期：2026-12-16 | 执行端：ChatGPT / Chat | 会话：ChatGPT-Chat-G2-20261216-01
基线：main @ 3843e577d1f578499cb5b7d0bf409ffe37a431a | 分支：chatgpt/g2-core-20261216-r2
状态：G2-00～11各自限定工作包完成（G2-11固定ARC诊断生成 PASS）；G2-12四类原生CAD生成覆盖已完成实现，等待四 fixture CI 实跑；G2整体 NOT VERIFIED。

## 1. 控制裁定

**G0 已完成并 PASS，G1 已完成并 PASS。G2 不重开 G0 生成形态研究，不重新学习/比较 A、B、C、D、E，不重新生成 ABCDE 验收样板。**

G0 的生成算法、风格档案、布局/咬合、共享缝自然曲率、固定样本、120m²已有输出、DXF 和 AutoCAD 回读作为已验收阶段资产保留。G2 不重新选择生成路线、不另造形态模型、不更改 G0 原图、参数、锁定文件、几何和报告。

G1 Engine Port v1.0 是唯一接口合同。G2 的目标是把已通过的 G0 生成成果接入并验证 G1 合同，补齐尚未验证的精度、来源映射、运行时桥接和失败语义；不是再开发一个生成器。

## 2. 已有证据（直接复用）

### G0
- PR #58/#59 已合并；`development/records/G0-CLOSURE/README.md` 记载 G0 11/11 完成标准 PASS。
- 固定曲线集 48/48；ABCDE seed 999 已有重生成证据；复杂边界固定回归、120m²大样和施工 DXF 有正式记录。
- `development/records/G0-FIVE-JUNCTIONS/large/A-120m2-seed23-geometry.json`、report、DXF audit、AutoCAD 2024 readback 是现成 120m² 输出证据；不重跑。
- `development/records/NSS-NATURAL-SEAM-QUALITY-001/` 已有五风格自然曲率规则证据；不重新研究曲率/形态。
- `development/records/G0-LIVE-REGION/` 已有 ARC、ELLIPSE、SPLINE、bulge、hole 等原生 CAD 边界样例，供来源映射/接口转换核验，不作风格生成比较。

### G1
- PR #60 已合并，G1 架构与 Engine Port v1.0 PASS。
- `architecture/G1/ENGINE-API.md`、`schemas/`、`examples/` 是唯一请求/结果/任务消息合同。
- G1 定义 RFC 8785 JCS 请求摘要、source entity/span/transform provenance、节点/唯一共享缝/闭合面/邻接语义、异步 job_id 和独立 QA gates。
- G1 schema fixture 的容差数值是 fixture-only 占位值，不是生产默认值；生产容差仍须以证据导出。

## 3. 真正尚未关闭的 G2 缺口

| 缺口 | 已有 | G2只补齐的部分 |
|---|---|---|
| G0→G1 Engine Port 运行时桥接 | G1 schema/semantic validator 与 fixtures | 用真实 G0 归档输出做适配、请求/结果绑定、语义校验；不生成新铺装 |
| CAD 来源映射 | G0-LIVE-REGION 有 source_entities、spans、edge.source_interval/source_direction | 转成 G1 source_segment_mappings / BoundarySegments，检查参数区间、方向、transform 无漏段/重段 |
| 120m²输出来源信息 | G0 120m²几何、DXF、AutoCAD回读齐全 | 该几何 JSON 本身没有 source_entities/spans；只能做拓扑/DXF回读，缺 provenance 时拒绝生产请求，不得伪造 |
| 生产精度政策 | G0有历史阈值/曲线回读证据；G1列出9个精度字段 | 敏感性测试并形成版本化政策；证据不足则 candidate/NOT VERIFIED |
| 真实有效边口径 | G0有既有统计规则和项目负责人对弯曲/9边的裁定 | 区分真实形态转折与采样点；至少5条真实有效边；不为计数回退已接受的曲率，9边冲突如实记录 |
| 原料请求绑定 | G0有1200×600二维单块验算；G1定义多规格请求字段 | 验证 stock/stone_limits 进入请求并回显；未知厂家数据不得误报PASS |
| 产品级能力 | G1定义3D、nesting、编辑、导出等操作合同 | G2只验证必要接口/失败语义；3D切割、整批排样留给G5 |

边界说明：
- G0 PASS 是 G0 阶段技术验收；G1 PASS 是架构/接口合同验收；二者都不等于完整软件已发布。
- G0-LIVE-REGION 的 ARC/SPLINE 报告标记 diagnostic_only=true、production_released=false；它们是接口/来源映射诊断样例，不可升级为生产/视觉/加工 PASS。
- `governance/PROJECT-STATE.json` 中 source_baseline、runtime、endpoint_sync、visual、fabrication、drawing 等仍有 NOT VERIFIED 项。
- 1170×570 是历史压力试算，不是厂家规格；3D与批量排样不是 G2 的放行依据。

## 4. 修订后的 G2 开发计划

1. **G2-00 范围重置与证据基线（DONE）**：核验 PR #58/#59/#60；禁止重复 ABCDE；PR #63/#65 保留为历史候选实验，不合并、不作为 G2 PASS。
2. **G2-01 G0 基线适配与数据溯源**：只读读取 G0 geometry/report/DXF；区分含 provenance 与不含 provenance 的结果；来源不全时硬拒绝生产请求或标 diagnostic-only。
3. **G2-02 G1 规范拓扑转换**：G0 node/edge/owners 转成 G1 Node/Seam/BoundarySegment/Face/Adjacency；共享缝一个 ID、双侧反向引用；面闭合；验证端点、面积、覆盖、重叠、空洞。
4. **G2-03 生产精度与有效边政策**：覆盖 G1 要求的9个 tolerance fields；基于 G0 常量、曲线弦误差、CAD回读和敏感性证据导出；不猜生产默认值，不改 G0 形态。
5. **G2-04 原生 CAD 来源映射回读**：复用 ARC/ELLIPSE/SPLINE/bulge/hole fixtures；核验原生参数区间、方向、source entity、transform 和 chord-error；不生成新铺装。
6. **G2-05 原料请求绑定**：复用 G0 已有二维验算；验证 stock_specs、usable dimensions、kerf、allowance、stone_limits 的请求/结果绑定；不把历史试算当厂家规格。
7. **G2-06 回归与技术放行**：只运行新增适配器/语义测试和受影响 G1 测试；不重跑 G0 全套、不重生成 ABCDE、不做 seed 搜索；保存失败实体/坐标、命令、环境、耗时和回退方法。

## 5. 明确不属于 G2
- 不重新研究石材形态、凸凹咬合、方向分布、风格曲率或面积分布。
- 不重新学习/比较 A–E，不做五风格生成矩阵。
- 不重跑 120m²视觉样板；已有样板作为只读基线。
- 不修改 G0 generator、profiles、原图、seed、曲率参数或冻结资产。
- 不重开 0.8.6-dev，不提前做 G3 大规模核心重写。
- 不声称 UI、真实厂家 3D 加工、批量排样、G4视觉、G5施工交付或G6发布通过。

## 6. 执行治理与验收门
- G2 负责人：ChatGPT / Chat；用户明确要求不交给 Codex 或 WorkBuddy。
- 写入仅限 `research/g2_chatgpt/**`、`development/records/G2-CHATGPT/**`、本端署名日志和明确登记的控制索引。
- G0/G1冻结资产和 PR #63/#65 只读；不写 main、不 force-push。
- 不启用付费 API、模型升级、云算力或外部服务；真实额度读数未提供，不虚报。
- G2 PASS 必须有真实 G0 归档数据驱动的正反例、JCS请求绑定、共享缝/面拓扑语义、来源映射、精度政策证据、失败语义和 CI；schema fixture/mock 不能冒充真实引擎运行。
- G2 PASS 后才允许 G3 核心实现；G2 PASS 不代替 G4视觉、G5施工或G6发布验收。

## 7. 当前进度
| 工作包 | 状态 |
|---|---|
| G2-00 范围重置与证据基线 | DONE |
| G2-01 G0 基线适配与数据溯源 | DONE / PASS（仅G2-01范围） |
| G2-02 G1 规范拓扑转换 | DONE / PASS（诊断适配范围） |
| G2-03 生产精度/有效边政策 | DONE / PASS（候选证据包；非生产批准） |
| G2-04 原生 CAD 来源映射 | DONE / PASS（四类固定原始 CAD 回读） |
| G2-05 原料请求绑定 | DONE / PASS（请求/结果绑定诊断适配范围；真实厂家与生产 runtime 仍 NOT VERIFIED） |
| G2-06 回归与放行 | DONE / PASS（CI #49719472091：76/76 G2测试通过；G2-06新增27项测试全通过） |
| G2-07 原生 CAD→G1 validate_boundary 本地运行时 | DONE / PASS（CI #49725257405：83/83 G2；四类原始CAD同源映射144/311/237/482；G1 schema/治理/恢复/署名全部通过；仅诊断范围） |
| G2-08 120m²归档单块二维原料适配复核 | DONE / PASS（CI #49727002407：89/89 G2；761/761原料1200×600、历史净尺寸1170×570及200mm有效宽度复核通过；不替代原始CAD/vendor证据） |
| G2-09 原生 CAD→G1 generate 请求绑定 | DONE / PASS（CI #49729069166：90/90 G2；四类原生CAD生成完整G1 generate request envelope，FormatChecker严格校验；仅请求契约，不执行生成） |
| G2-10 冻结 G0 执行预检计划器 | DONE / PASS（CI #49730563588：100/100 G2；原始CAD SHA/风格A-E绑定、面积密度派生块数、诊断net映射与生产fail-closed 9/9测试通过；未调用生成器） |

## 8. 关键远端入口
- G0 PR #58: https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/pull/58
- G0 owner adjudication PR #59: https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/pull/59
- G1 Engine Port PR #60: https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/pull/60
- G2 controlling Issue #61: https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/issues/61
- Historical Codex PR #63 (not G2 release): https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/pull/63
- Historical WorkBuddy PR #65 (not G2 release): https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/pull/65
- Active G2 PR #70 (Draft; G2-07 native boundary runtime and current CI evidence): https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/pull/70
- Superseded PR #67/#69 are closed; no changes from them were merged.


## 9. G2-01 完成报告（CI Run #49708215220）

G2-01 的只读适配/溯源测试于 2026-12-16 通过 GitHub Actions Run #49708215220（commit `2de615f45b4f7119202179bc832ad6cb02e3fa23`）。独立报告：`development/records/G2-CHATGPT/G2-01-READONLY-ADAPTER-REPORT.md`。

- 6/6 G2 bridge tests PASS；G1 schema、governance、recovery、30 governance unit tests 和 named attribution PASS。
- 120m²既有输出：761 faces、2177 shared seams、107 boundary segments、1524 canonical endpoint nodes；zero four-way；coverage delta ≤ 1e-3 mm²、overlap ≤ 1e-3 mm²、boundary drift ≤ 1e-6 mm、per-face area delta ≤ 0.1 mm²。
- 发现并隔离 G0 legacy node IDs 760/761 的编号复用：同一旧编号关联两个不同坐标。G2 使用精确 XY 端点建立 canonical node IDs，不吸附、不移动、不修改 G0 几何。
- 120m² geometry JSON 缺少 source_entities/source_spans/input_sha256，已按规则拒绝将其冒充完整 G1 生产请求。
- 既有 A seed43 ARC/SPLINE/bulge/hole 边界样例全部通过 G1 diagnostic request schema；它们是来源映射测试，不是 A–E 风格测试或新生成。
- G0-LIVE-REGION reports 仍标记 diagnostic_only=true、production_released=false；0.01 mm 是原报告 chord-error 上限，G2-01 未宣称已独立重算 native curve error。

G2-01/02/03-candidate-evidence/04 均已在各自限定范围通过；G2-05/06 仍待完成。G2 整体仍 NOT VERIFIED。


G2-02 当前实施：使用 G0 已归档 120m² A 输出和单独标记的合成矩形来源测试夹具，验证 G1 Node/Seam/BoundarySegment/Face/Adjacency 的规范转换。合成来源仅用于接口诊断，所有 G1 QA gates 必须保持 NOT VERIFIED；不冒充原始 CAD 来源或生产运行。

## 10. G2-02 完成报告（CI Run #49709483376）

G2-02 的 G0→G1 规范拓扑转换于 2026-12-16 通过 GitHub Actions Run #49709483376（commit `242ff80cc6e8c13e666ac1706fa34dbf912cefb7`）。独立报告：`development/records/G2-CHATGPT/G2-02-G1-TOPOLOGY-CONVERSION-REPORT.md`。

- G0 归档 120m² A seed23 输出被转换成 schema-valid G1 diagnostic result；未运行 generator。
- G1 result schema 与跨对象语义校验通过：761 faces、2177 seams、107 boundary segments、1524 canonical nodes；共享缝双面反向引用，边界段单面引用，adjacency/node incidence/grade area 全部一致。
- 来源使用明确标记的 synthetic rectangle diagnostic fixture，不冒充原始用户 CAD；G1 design/fabrication/delivery QA 全部保持 NOT VERIFIED。
- 7/7 G2 bridge tests PASS；G1 schema validator、governance integrity、recovery integrity、30 governance tests、6 named update logs / 20 changed paths 均 PASS。

G2-02 PASS 仅表示诊断适配器的拓扑转换合同成立，不表示生产运行时、真实 CAD 来源回读、生产精度、加工或交付 PASS。G2-03 继续处理生产精度政策与有效边计数证据。


## 11. G2-03 生产精度与有效边政策（DONE / 候选证据包）

详细矩阵：`development/records/G2-CHATGPT/G2-03-PRECISION-EVIDENCE-MATRIX.md`。
机器复算结果：`development/records/G2-CHATGPT/G2-03-EFFECTIVE-EDGE-SENSITIVITY.json`。
机器候选政策：`research/g2_chatgpt/precision-candidate-evidence.json`。

- 九项 tolerance fields 均有候选值或明确操作语义；整体仍 `candidate_not_approved`，不得进入 production request。
- 旧 G0 六组敏感性脚本未修改实际 `ring_edges.WINDOW/TURN`，原“直方图完全一致”结论已正式作废；G0 文件只读保留。
- 新 G2 复算器对 3×4 共 12 组阈值进行全因子敏感性测试，使用 10 份已存 G0 几何；不运行生成器、不修改任何 G0 文件。
- G0 有两套计数：GradeClassifier `effective_edges` 与凸转折 `circular_edges`。G1 `genuine_effective_edge_count` 已明确映射到 `circular_edges`，缺失即拒绝，不允许回退。
- 0.15° / 140mm 是当前固定证据范围内唯一同时保持 61m²、120m² A 样板 5–8 边的优先候选；原始 bulge 的一块九边例外继续保留为不通过，不 clamp。
- CI Run #49712609867：19/19 G2 regression tests、30/30 governance tests、schema/governance/recovery/attribution 全部 PASS。

G2-03 PASS 仅表示候选证据与回归包完成，不代表生产容差已批准。G2-06 集成回归与技术负责人签署前，不得启用候选生产值。

## 12. G2-04 原生 CAD 曲线独立回读（DONE / PASS，固定样本范围）

报告：`development/records/G2-CHATGPT/G2-04-NATIVE-CAD-READBACK-REPORT.md`；CI Run #49711005491（commit `5dcfa7af8be4f4d334bc39e508082b5b8eab0a3b`）完整成功。

从 `G0-LIVE-REGION/curves.zip` 提取四份原始 CAD DXF，并分别与 `curve-members.json` 及 G0 geometry.input_sha256 完全匹配；通过 ezdxf 原实体独立求值 257 点/边界段。ARC/SPLINE/bulge/孔洞四类 source intervals 全覆盖，最大原生顶点偏差 2.96e-12 mm，最大端点偏差 2.73e-12 mm，最大弦差 0.0099684 mm，均满足既有 0.01 mm 候选界限。无铺装生成；G0 报告仍 diagnostic_only=true、production_released=false。

G2-04 PASS 只覆盖这四份固定 CAD 输入，不代表任意客户 CAD 或生产软件运行时已通过。

## 13. G2-03 / G2-04 组合回归与当前下一步

CI Run #49712609867（commit `ad4d4e0d217818aa6bc18ce808f035f2b8ffaa79`）：
- G2 bridge + precision + native CAD + tolerance geometry：19/19 PASS；
- governance unit tests：30/30 PASS；
- G1 schema validator：PASS；
- governance integrity / recovery integrity / named attribution：PASS。

下一工作包是 G2-05 原料请求绑定，然后 G2-06 对全部 G2 桥接/来源/精度/加工/失败语义做最终集成回归。G2 整体仍 NOT VERIFIED；G3 尚未放行。


## 14. G2-05 原料规格与加工请求绑定（DONE / PASS，诊断适配范围）

报告：`development/records/G2-CHATGPT/G2-05-FABRICATION-BINDING-REPORT.md`。
实现：`research/g2_chatgpt/fabrication_binding.py`；回归：`research/g2_chatgpt/test_fabrication_binding.py`。

- G1 generation fabrication 请求字段、stockSpec、stoneLimits 与 operation payloads 的结构差异已审计；未修改 G1 schema。
- RFC 8785 request hash 绑定 generation、piece-fit、3D-cut、nesting、validate-fabrication 请求/结果；可核对持久化 request digest。
- 同时绑定四项核心 stone limits；核对 gross/usable 尺寸、kerf、allowance、厚度、库存、工艺、方向、旋转/镜像、stock ID 和 spec revision。
- stock/operation 重复 kerf/allowance 等字段不一致时拒绝；nesting 数量、unplaced/placed、面积/损耗/利用率摘要核对。
- 未知供应商证明、可用尺寸、厚度、库存或颈宽测量能力时 fail-closed，不得报生产 PASS。
- 历史 5mm kerf + 10mm trim 仅是 0.8.6 每侧试算 fixture，不是供应商数据；旧 per-side usable 尺寸公式仅作为 candidate，不升级默认值。
- G1 generation StockSpec 缺少 usable_outline；piece-fit result 缺少 neck-width 独立指标；validate-fabrication result 缺少 vendor_data_completeness 专用 gate。缺口已登记，不改 G1 已验收 schema。
- CI Run #49715515754（commit `f3b3802a2e08c03b1bf41f9cfde1fcec69e7e324`）：49/49 G2 tests、30/30 governance tests、G1 schema、governance/recovery integrity、named attribution 全部 PASS。

G2-05 PASS 仅代表请求/结果绑定和诊断合同通过；无真实供应商资料、无生产引擎实际加工/排样运行。G2 整体仍 NOT VERIFIED。

## 15. G2-06 下一步

G2-06 对 G2-01～05 做统一集成回归，检查桥接、source provenance、候选精度政策、stock spec revision、请求/结果 hash、失败语义和 QA gate 不可晋升。禁止重跑 G0 generator、重生成 ABCDE、修改 G0/G1 冻结资产。G2-06 完成并由技术负责人放行前，G3 保持 BLOCKED。


## 16. G2-06 集成回归实施（2026-12-16）

实现文件：`research/g2_chatgpt/test_g2_integrated_regression.py`。当前报告：`development/records/G2-CHATGPT/G2-06-INTEGRATED-REGRESSION-REPORT.md`。

本次统一回归新增 10 项测试，覆盖 G0 120m² 冻结拓扑、provenance 缺失拒绝、G1 诊断拓扑语义、四类原生 CAD 来源哈希/区间/弦差、12 组候选精度敏感性、供应商缺失 fail-closed、RFC 8785 请求/结果绑定、stock/stone_limits/spec_revision 绑定、加工综合 gate revision/供应商子门，以及 diagnostic-only QA 禁止晋升。

严格不调用 G0 generator、不重生成 ABCDE、不修改 G0/G1 冻结资产/schema/生产容差；不进行 seed 或参数扫描。合成来源和供应商数据只用于诊断/单测，不能作为生产证据。

本次新增测试已推送分支；GitHub Actions 实际运行尚待 PR 检查，当前 G2-06 状态保持 IN PROGRESS / NOT VERIFIED，不提前宣告通过。完整记录见 G2-06 报告。


## 17. G2-06 集成回归实跑结果（2026-12-16）

G2-06 报告：`development/records/G2-CHATGPT/G2-06-INTEGRATED-REGRESSION-REPORT.md`。  
GitHub Actions Run #49718517010，commit `ce3bb3a5a2c175c6ef7dc2b59ce41689da87f6f5`，结论 SUCCESS。

- G2 全套回归 59/59 PASS，其中 G2-06 新增集成测试 10/10 PASS（22.930s）。
- G1 schema validator PASS。
- Governance integrity PASS；Recovery integrity PASS（CRC、223 项源码清单、64 项 wheel 文件校验）。
- Governance unit tests 30/30 PASS（1.509s）。
- Named attribution PASS：18 份署名日志覆盖 47 个变更路径。
- 本轮无失败实体/坐标，无修复重试；没有运行生成器、没有重生成 ABCDE、没有修改 G0/G1 冻结资产。

**G2-06 回归工作包关闭为 DONE/PASS；G2 总体仍 NOT VERIFIED，G3 仍 BLOCKED。** 生产放行尚缺：九项精度值正式批准、120m² 原始 CAD provenance（不得用 synthetic fixture 替代）、真实供应商规格与证明，以及真实 G0→G1 生产 runtime 证据。G2-06 的 CI 通过不等于这些生产条件已满足。


## 18. G2-06 异步任务生命周期补充（2026-12-16）

对照 Issue #61 的原始 G2 范围与 G1 Engine API 后，确认 G2-06 还必须覆盖异步任务 accepted/event/terminal/error/cancel 语义。首批 CI #49718517010 已通过 10 项集成测试及 59 项原有 G2 回归，但该批尚未建立有状态的消息生命周期接收验证，因此不关闭 G2-06。

新增实现：
- `research/g2_chatgpt/job_lifecycle.py`：校验原请求 JCS digest；accepted ack 的 request_id/operation/digest/job_id 绑定；event 与 accepted job 绑定；重复 started 拒绝；terminal exactly once；terminal 后事件拒绝；异步 terminal 必须携带已登记 job_id；cancel 使用独立 request_id/digest，绑定目标 job_id，cancel ack 不代替原任务 terminal。
- `research/g2_chatgpt/test_g2_job_lifecycle.py`：16 项固定正反例，覆盖 acceptance、request/digest/job mismatch、events、duplicate terminal、post-terminal events、failed/cancelled terminal、missing async job_id、独立 cancel control flow、cancel ack target echo 和 replay 防护。
- `research/g2_chatgpt/README.md` 增加单独运行命令与边界声明。

第二批 GitHub Actions 尚未执行。测试仍只使用固定消息 fixture，不启动生产 worker、队列或几何生成器；不重生成 ABCDE、不修改 G0/G1 冻结合同。G2-06 保持 IN PROGRESS，待第二批 CI 通过后再评估是否满足技术放行。


## 19. G2-06 最终放行证据（2026-12-16）

GitHub Actions Run #49719472091，commit `408ed0107250ebbc24d82bf373c4245a6d27602b`，SUCCESS：
- G2 回归：76/76 PASS，22.360s。
- G2-06 新增 27/27 PASS（首批10项由 Run #49718517010 验证；异步生命周期17项由本轮验证）。
- G1 schema / governance integrity / recovery integrity：PASS。
- Governance unit tests：30/30 PASS，1.588s。
- Attribution：21 份署名日志 / 52 个变更路径 PASS。
- 新增异步消息 guard 覆盖 accepted/event/terminal/error/cancel 绑定、唯一终态、终态后禁止事件、cancel独立request_id与目标job_id、失败实体ID/坐标保留。

**G2-06 工作包 DONE/PASS。** 这不是 G2 全阶段生产放行。G2 仍 NOT VERIFIED、G3 仍 BLOCKED，原因是生产容差正式批准、120m²原始 CAD provenance、真实供应商证据、生产 worker/runtime 与真实 3D 切割/批量 nesting 证据尚未成立。不得以 fixture 或回归 PASS 代替这些生产条件。


## 20. G2-07 原生 CAD → G1 validate_boundary 本地运行时（DONE / PASS）

独立报告：`development/records/G2-CHATGPT/G2-NATIVE-BOUNDARY-RUNTIME-REPORT.md`。  
实现：`research/g2_chatgpt/native_boundary_runtime.py`；测试：`research/g2_chatgpt/test_native_boundary_runtime.py`。  
CI Run #49725257405，commit `9310e7dc5f6e31875ab8e0a38c5a048ae857f23d`：G2 83/83、G1 schema、governance integrity、recovery integrity、governance tests 30/30、attribution 25 logs / 58 changed paths 全部 PASS。

该 worker 是实际独立 Python NDJSON 进程，支持 G1 `capabilities` 与 `validate_boundary`；校验 RFC 8785 请求摘要、accepted/event/result/error 消息、闭合/自交/孔洞、source entity/span、方向与完整参数区间。它不广告/不模拟 `generate`；generate 请求明确失败 `OPERATION_NOT_SUPPORTED`。

### 原生 CAD 同源验证结果

四类原始 G0-LIVE-REGION CAD 输入与 G0 geometry.input_sha256 一致，原生曲线 257 点/段独立回读通过，G0 拓扑每类均为 38 faces、四岔为0。每个 G1 normalized ring segment 均有独立 native source parameter mapping：

| 案例 | 原生实体 / spans | G0 边界 edge | G1 normalized segment / mapping |
|---|---:|---:|---:|
| ARC | 4 / 4 | 30 | 144 |
| SPLINE | 4 / 4 | 38 | 311 |
| Bulge | 1 / 4 | 32 | 237 |
| Hole | 2 / 5 | 50 | 482 |

根因是旧适配器每条 G0 edge 只生成一条 G1 mapping，但一条曲线 edge 可能包含多个采样点。修复后，G2 从原始 CAD Span.samples 取得真实参数序列，为每个相邻采样弦段创建一个 G1 mapping，并以每段 257 点测量 chord error；完整参数域无漏段/重段，且方向按环遍历反向处理。未做参数线性插值、未伪造来源。

四个结果的 region geometry 均 valid、closed、无自交、无重复边、孔洞包含关系 valid、source_mapping complete；overall_validity 为 `needs_review`，因为生产 tolerance policy 仍为 candidate。

### G2 总体仍未放行的条件

1. 九项生产 tolerance 仍 `candidate_not_approved`。
2. 120m² seed23 归档几何仍缺原始 CAD entities/spans/input SHA；四类固定 CAD 样例不能替代该样板原始来源。
3. 没有真实厂家 stock specification / vendor proof。G1 `evaluate_piece_fit` 的 stock schema 要求正数 `height_mm`；仅有 1200×600 平面尺寸不足以构造真实厂家规格，不得填入虚构厚度。
4. 当前本地 worker 只执行 boundary validation，不执行生产 G0→G1 generate。

3D切割与整批排样属于 G5，不是 G2 放行条件。G2-07 只关闭原生 CAD boundary validation 的诊断运行时工作包；G2整体 NOT VERIFIED，G3继续 BLOCKED。


## 21. G2-08 120m²归档单块二维原料适配复核（DONE / PASS）

报告：`development/records/G2-CHATGPT/G2-08-ARCHIVED-2D-PIECE-FIT-REPORT.md`。实现：`research/g2_chatgpt/piece_fit_audit.py`；测试：`research/g2_chatgpt/test_piece_fit_audit.py`。

只读重建 A-120m²-seed23 的761块封存几何，复用归档连续旋转 exact_stock_fit 算法，逐块重新核验：
- 原料1200×600：761/761通过；
- 历史净尺寸1170×570：761/761通过；
- 200mm有效宽度底线：761/761通过，最小203.394023mm；
- 每块 report 顺序与几何 owner ID 通过面积对应；原始 raw-stock 指标761/761复现，net fixture 标记761/761复现，数值误差≤1e-7。

CI Run #49727002407，commit `ebd86087547f5d75abb5ed5368826eda9f200bc5`：G2 89/89、G1 schema、治理/恢复、治理测试30/30、署名29 logs / 66 paths 全部PASS。

**边界**：此结果是封存几何的二维复核，不是重新生成，也不证明原始CAD来源完整。该120m²几何仍缺原始CAD input SHA/entities/spans；G1 stockSpec 要求正数 `height_mm`，而归档没有厂家厚度/真实供应商资料，因此不能构造生产 `evaluate_piece_fit` 请求，不得填入虚构厚度。3D切割与批量排样属于G5。

G2-08 DONE/PASS；G2总体仍NOT VERIFIED，G3继续BLOCKED。


## 22. G2-09 原生 CAD → G1 generate 请求契约绑定（DONE / PASS）

报告：`development/records/G2-CHATGPT/G2-09-NATIVE-GENERATE-REQUEST-BINDING-REPORT.md`。

修复一个之前动态请求测试漏检的格式缺陷：G1 `generation-request.schema.json` 要求 `style.profile_id` 为 UUID；旧适配器却将"A"等人类可读风格键直接写入。之前动态验证未启用 FormatChecker，导致错误未暴露。

修复后：
- profile_id 使用源意向图 SHA-256 派生的确定性 UUIDv5；
- source_image_sha256 保留原始意向图真实 SHA；
- generation-request payload 与 engine request envelope 均使用 FormatChecker；
- generation-result 的动态 schema 测试也启用 FormatChecker。

ARC/SPLINE/bulge/hole 四类原始 CAD 均生成完整 G1 `generate` request envelope，source_asset_sha256绑定原始CAD SHA，source_image_sha256绑定G0 style SHA；per-chord mapping数量144/311/237/482，全部严格 schema 通过。请求均标记 `diagnostic_only=true`。

CI Run #49729069166，commit `d97af78393b188c74721a35f71ccea6215a911c8`：G2 90/90、G1 schema、治理/恢复、治理单测30/30、署名34 logs / 72 paths 全部PASS。

**重要边界**：本工作包仅完成 G1 generate 请求构造与校验；本地 worker 仍明确不执行 generate，不调用G0生成器、不伪造结果、不使用虚构stock高度/厂家资料。生产G0执行适配器仍未实现。

## 23. G2-10 下一步技术路线

下一工作包应是**冻结 G0 生成器的只读执行适配器**，不是新生成算法：
1. 基于原始 source_asset_sha256 的 content-addressed asset resolver，拒绝哈希不符或找不到的源文件；
2. style profile UUID/source image SHA → 冻结 G0 A-E profile 的唯一映射；
3. 从 G1 请求的 boundary area、style profile 与 stone_limits 得出可审计的确定性 piece count；若无法唯一导出，拒绝生成，不猜；
4. 从真实 stock_specs 映射可用 net 尺寸；仅 diagnostic fixture 可使用明确标记的 G0 historical net；
5. 单次固定 seed 调用冻结 G0 generator，不修改G0源码、不做seed扫描/回退；
6. 将真实G0 geometry/report 转换为 G1 generation-result，并启用FormatChecker及跨对象语义校验。

在 original 120m² CAD provenance、approved tolerance policy、真实 stock height/vendor spec 不齐全时，任何请求只能诊断运行或明确 fail-closed，不得宣称生产通过。


## 24. G2-10 冻结 G0 执行预检计划器（DONE / PASS）

报告：`development/records/G2-CHATGPT/G2-10-G0-EXECUTION-PREFLIGHT-REPORT.md`。实现：`research/g2_chatgpt/g0_execution_plan.py`；测试：`research/g2_chatgpt/test_g0_execution_plan.py`。

该计划器在不调用G0生成器的前提下，将G1 generate request转换为可审计的冻结G0执行计划：
- 原始CAD：按source_asset_sha256从G0 curve-members.json/ZIP解析唯一原始DXF，并独立复算SHA；
- 风格：按source_image_sha256唯一映射冻结A-E profile，校验与G0 bridge相同namespace的UUIDv5；
- 数量：按真实边界多环面积 × G0 A-E冻结参考块数/参考面积确定性派生；G1 schema不接受任意target_piece_count；
- 原料：无stock_specs时，仅diagnostic_only可使用明确标记的G0历史net 1170×570；生产必须提供vendor/specification、正数height、kerf/allowance及usable rectangular net；
- 容差：生产必须是approved且在登记表中存在；当前approved registry为空，故生产请求明确阻断。

四个A风格原生CAD样本的派生数量：
ARC 38（归档38）、SPLINE 37（归档38）、BULGE 39（归档38）、HOLE 39（归档38）。该差异表明面积密度派生是确定性候选政策，不能直接冒充已验收生产数量政策；G2-11必须用固定seed调用一次G0验证实际结果，不能偷偷调参/换seed。

CI Run #49730563588，commit `eb5e5115b081eae3de937450e15a9ea2537a0049`：G2 100/100、G2-10 9/9、G1 schema、治理/恢复、治理单测30/30、署名37 logs / 78 paths 全部PASS。

**G2-10 DONE/PASS（仅执行计划预检）。G0 generator仍未调用，G1 generation-result新生成结果转换仍未验证。** 下一步G2-11：固定原生CAD + 固定seed，调用冻结G0生成器一次，生成真实geometry/report，再转G1 generation-result；不做seed扫描、不修改G0。缺少原始120m² CAD provenance、approved tolerances及真实厂家stock证明的生产阻断继续保留。


## 21. G2-07 Worker 来源信任边界修复（2026-12-16）

复核 G2-07 运行时后发现：原生 CAD 独立复核此前主要在 request builder 执行，Worker 自身只校验客户端提交的 source mappings/chord-error。为满足 G1 runtime 要求，已在活动 PR #70 分支补齐 worker-side source re-evaluation：

- Worker 从冻结 `curve-members.json` 按 source SHA 定位四份原始诊断 CAD，并从 ZIP 重开原始 DXF 字节。
- Worker 独立复算 native entity/span/parameter interval/transform/per-chord chord error 与完整 G1 mappings。
- 用 RFC 8785 JCS 比较请求 source SHA、units、transform、entities、spans 和 regions/mappings。
- 请求方即使修改 chord error 或 affine transform 后重新计算合法 request digest，Worker 仍应返回 correlated failed terminal。
- 不完整映射继续 `needs_review`；未知 SHA fail-closed。
- 当前 resolver 仅支持 ARC/SPLINE/bulge/hole 四份固定诊断 CAD，不是通用 managed-asset resolver。

新增两项 adversarial tests，当前 CI 待执行。先前 G2-07 Run #49725257405 只证明原有边界 worker/四类映射流程；不将其误记为本次 worker-side source integrity 改动的验证。待当前 HEAD CI 通过后更新 G2-07 报告，再按既定 G2-11 单次固定 seed 执行与 G1 generation-result 转换推进。不得扫描 seed、不得修改 G0，不重新生成 ABCDE。


## 25. G2-11 固定 ARC 原生 CAD 生成与 G1 结果转换（DONE / PASS）

G2-11 在固定诊断范围内完成真实 G0→G1 运行时桥接。原始 ARC CAD SHA `c70e1f0f650975ea86ce1889e54f1e3fc47b80bfed29128f61f711940ffa8837`，style A、seed 43、38 pieces、1170×570 mm 历史诊断 net；冻结 G0 generator 单次调用且 local gate PASS。

CI Run #49746629226，commit `b01f3ce479a7c36824ff6cc10e12388df52ee45d` SUCCESS：
- G2 112/112 PASS；G1 schema、完整语义/来源映射、RFC 8785 请求/结果绑定 PASS；
- G0 38 faces、90 unique two-sided seams、29 boundary edges；
- G1 123 source-only request mappings → 144 result boundary segments；
- 29 boundary nodes/edges reconciled，21 shared-seam endpoints 通过 canonical node ID 更新；最大位移0.009892469947861846mm ≤ 0.01mm；
- Governance integrity、recovery integrity PASS；治理测试30/30；署名44 logs / 101 changed paths PASS。

证据报告：`G2-11-FIXED-G0-GENERATION-REPORT.md`；artifact ID `16974357412`，SHA-256 `5b85c472ceeb6fa181283eaae47a1e6f4270439b9593071bc418479efeebcc78`。

**边界**：G2-11 仅证明固定 ARC 诊断场景的 G0→G1 转换，不等于任意 CAD、视觉、加工或生产放行。九项生产容差未批准，A-120m2-seed23原始CAD来源未恢复，真实厂家stock/height证据仍缺失。G2总体仍NOT VERIFIED，G3 BLOCKED。

## 26. G2-12 四类原生 CAD 固定诊断生成覆盖（功能诊断PASS；署名审计修正待复跑）

首轮CI #49751575362（commit `eb3044a7c9756c8c92daf9669074cb53c67c7841`）运行119项测试，6个失败子断言全部源于SPLINE同一个mapping chord-error比较：
- 四份原始CAD SHA均准确；style A、seed43、数量38/37/39/39；四例G0都只调用一次且local_pass=true；
- ARC、bulge、hole的G1 result schema/semantic/source mapping/topology/area/JCS全部通过；
- SPLINE的37块G0生成通过（四岔0、面积误差0、重叠9.31e-10mm²、CAD delta 0），G1转换在一条映射上被拒；
- SPLINE child采样弦差0.00271027210404524mm，parent映射257点采样最大值0.0027102601509304152mm，差1.1953e-8mm；二者均低于0.01mm候选限值。根因是父映射和子段各自使用不同相位的257点采样网格，父映射样本最大值不是保守上界；
- 另修正错误失败元数据：G0已成功调用，但旧异常分支误写generator_invoked=false。修复后所有G0之后的映射错误必须保留真实一次调用、fixture、source SHA、seed/count和输出目录。

第一轮修正：request mapping的弦差字段记录“实际257点样本最大值 + 最多1e-7mm保守采样上界余量”，并封顶于原0.01mm候选限值；actual child segment弦差仍独立实测并直接与原0.01mm限值比较，未放宽几何政策。

第二轮CI #49752920527确认该采样差异已解决，但SPLINE边界节点23协调位移0.0113152654mm，超过原0.01mm上限0.0013152654mm。不能提高容差；需要把source-only request ring自适应细分，使用原生CAD曲线参数中点直接求值，使每个请求映射弦的实测误差≤0.005mm（原限值一半）。原始CAD外轮廓、G0生成器、seed/数量和0.01mm协调门槛均不改变。最大递归深度12，达不到目标就失败关闭；测试同时检查实际误差≤0.005、映射上界≤0.01及SPLINE确实发生细分。

首轮/第二轮四份独立artifact及SHA清单分别见 `G2-12-FIRST-RUNS/49751575362/`、`G2-12-FIRST-RUNS/49752920527/`。第三轮完整CI需四类G1全部通过及治理/恢复/署名通过后才能关闭G2-12。G2总体仍NOT VERIFIED，G3继续BLOCKED。

## 27. 120m² 原始 CAD 来源追溯（部分找回，不得混用）

在Library的2026-12-08 Codex handoff archive中找回 `m9_07_120sqm_outline.dxf`，SHA-256 `58f1e4b856f9778d9f917e8a5b12ad255ce7f325387750c1a96e8f8fe3dff2d0`，为12000×10000mm闭合矩形。其边界与 `NSS-A-120sqm-frozen-baseline.zip/review-candidate.dxf` 的0A外轮廓对称差为0。

该文件是M9-07矩形基准输入，**不是** A-120m2-seed23（输出尺寸16766×7153mm）的原始输入，禁止替代或混称。A-120m2-seed23当前仅有生成几何、report、construction/network DXF与AutoCAD回读，缺原始CAD SHA/entities/spans/原始run manifest；继续NOT RECOVERED。详见 `G2-12-120M2-SOURCE-PROVENANCE-AUDIT.md` 与同名JSON。


## 27. G2-12 优化版四夹具实跑结果与署名审计收尾

CI #49755082597（commit `00e8a2f788a1f9e3cd4b1a374514a9600647d08b`）：
- G2回归119/119 PASS；G1 schema/semantic/source mapping/JCS PASS；
- ARC/SPLINE/bulge/hole四例G0均单次调用、returncode0、local_pass；四例G1结果全部通过；
- 实际请求曲线弦差均≤0.005mm；边界节点最大位移分别0.004928/0.002331/0.004626/0.002998mm，全部低于原0.01mm门槛；
- 治理完整性PASS、恢复完整性PASS、治理测试30/30 PASS；
- 唯一失败为署名审计，指出5份历史证据文件没有被之前的更新日志files字段覆盖。没有修改历史日志，新增一份署名纠正日志补齐这5条路径，再完整复跑。

四份优化版artifact及SHA见 `G2-12-PASS-RUNS/49755082597/`。G2-12功能诊断范围PASS；全流程署名治理待复跑。整体G2仍NOT VERIFIED，生产证据/公差/seed23原始CAD来源等其他门槛仍在，G3 BLOCKED。

## 28. G2-12 四类固定 CAD 诊断生成与完整治理工作流（DONE / PASS）

最终完整 CI：[Run #49756121762](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49756121762)，commit `e6690c8f564fd48961105bf8815ac60fbdbf4487`，SUCCESS：
- G2 回归 119/119 PASS；ARC/SPLINE/bulge/hole 四类固定原生 CAD 各调用冻结 G0 一次，G0 local gate 与 G1 generation-result 全链路通过。
- G1 schema、语义拓扑、source mapping、RFC 8785 JCS 绑定、request-ring reconciliation PASS。
- Governance integrity、recovery integrity PASS；治理单测 30/30 PASS。
- Named attribution 49 份署名更新日志覆盖 120 个变更路径 PASS。
- 五份独立 CI artifact（G2-11 ARC + G2-12 四类）均保存 90 天，SHA/ID 见 `G2-12-PASS-RUNS/49756121762/artifact-manifest.json`。

G2-12 限定诊断工作包 DONE/PASS。它不代表任意用户 CAD、生产容差、真实厂家原料或生产加工通过。G2总体仍 NOT VERIFIED；G3继续 BLOCKED。

## 29. 下一阶段 G2-13：生产输入与精度政策证据闭环（未放行）

G2-12完成后，不再重复四夹具诊断矩阵，也不重跑 ABCDE。下一步聚焦剩余真实生产阻断：
1. 对九项 candidate tolerance 建立可追溯的生产证据矩阵：字段定义、固定样本覆盖、跨四类原生 CAD 的实测分布、敏感性与失败反例、数值误差预算、影响面和适用范围。现有候选值不得自动提升为 approved。
2. 将候选精度政策与实际 G0/G1 运行结果逐项对照；对没有充分证据的字段明确标为需要额外来源/工程确认，不以 CI 通过替代精度批准。
3. 真实厂家 stock spec 必须有可核验原始规格文件、供应商身份、规格编号/修订、毛料与可用长宽高、kerf/allowance、工艺/方向限制及文件 SHA。没有来源就 fail-closed；不得补造厚度或供应商。
4. 继续追溯 A-120m2-seed23 的原始 CAD / 同批运行包；禁止把 M9-07 12,000×10,000 mm 矩形源或生成后的 construction DXF 伪装为 seed23 原始输入。
5. 生产 gate 需由有权方正式批准 tolerance 与供应商数据；ChatGPT可完成技术证据整理和一致性验证，但不得伪造外部批准或供应商证明。

当前生产阻断：九项 tolerance candidate_not_approved；seed23 原始 CAD NOT RECOVERED；真实供应商 stock/height 证明缺失。故 G2总体 NOT VERIFIED，G3 BLOCKED。


## 30. G2-13A/B 生产精度与外部输入审计进展

G2-13A 四夹具精度交叉审计已完成，见 `G2-13A-FOUR-FIXTURE-PRECISION-AUDIT.md/.json`。四类 153 块全部满足 G1 genuine effective edge 5–8；共享缝/边界端点到 canonical node 残差0；native chord error 最大0.004946mm；boundary node movement 最大0.004928mm；最短完整共享缝183.034mm；四岔/近四岔0、G0面积误差0。该证据增强但不批准九项 candidate tolerance。

G2-13B 供应商原料证据检索已完成，见 `G2-13B-VENDOR-STOCK-EVIDENCE-AUDIT.md/.json`。检索到的是用户产品要求和历史开发资料，没有找到真实供应商原始规格书/证明、供应商身份、规格编号、毛料高度、成品厚度、锯缝/余量或可用尺寸。G1 fabrication 继续 NOT VERIFIED；不得用1200×600二维验算或1170×570诊断净尺寸冒充厂家规格。

A-120m2-seed23 provenance 搜索进一步扩大到 2026-12-08 handoff ZIP 内全部32个 DXF（26,925,353 bytes），程序化检查其实体范围；没有发现与16,766×7,153mm输出范围接近（±1,500mm）的原始CAD。M9-07两个矩形输入分别为12,000×10,000和15,000×8,000mm，均非seed23来源。仍标记 NOT RECOVERED；不能排除用户其他历史归档/本地工作站还有原件。

生产容差仍须正式批准，供应商数据及 seed23 原始CAD仍是外部来源依赖。G2总体 NOT VERIFIED，G3 BLOCKED。


## 31. G2-13C/D 独立证据审计（2026-12-16）

G2-13C报告与机器结果：`G2-13C-FOUR-FIXTURE-PRECISION-AUDIT.md/.json`；审计器与回归：`research/g2_chatgpt/precision_artifact_audit.py`、`test_precision_artifact_audit.py`。四个G2-12 Actions ZIP均按固定ZIP SHA、原始CAD SHA及每份8个内部输出hash校验；153/153面满足5–8真实有效边，357条共享缝各由两个面反向引用，canonical endpoint残差0，最大原生弦差0.004945567mm，最大边界节点位移0.004927760mm，0.001mm非相邻缝近接对为0。独立审计和本地两项回归测试通过。**九项容差仍全部candidate_not_approved**；固定四夹具证据不代表任意CAD或生产批准。Actions ZIP未持久化入仓库；ID与SHA已登记。

G2-13D报告与机器结果：`G2-13D-SOURCE-AND-SUPPLIER-PROVENANCE-AUDIT.md/.json`。仓库完整递归树1374项，seed23现有项目只有生成几何、report、construction/network DXF、AutoCAD readback/audit和实体清单；readback的input明确为生成后的construction.dxf，不是原始输入。M9-07 12000×10000mm矩形、15×8m替代矩形、seed1022同尺寸报告均不是seed23来源。12/8 handoff ZIP已由G2-12枚举32个DXF，未发现匹配/接近源；manifest核验14个part组成同一279,512,487-byte archive。另两份Library ZIP因平台拒绝raw-byte materialization而标记UNINSPECTED，未声称已检查内部。没有找到真实供应商规格书/证明，stock L/W/H、成品厚度、kerf、余量、usable L/W/H和切割方向均NOT VERIFIED。

下一步G2-13E：只审计现有生产预检的来源provenance、九项容差批准状态和供应商证据三个独立fail-closed门；使用固定正反例和现有回归，不调用G0 generator、不重测ABCDE、不修改G0/G1冻结合同。G2整体仍NOT VERIFIED，G3 BLOCKED。


## 32. G2-13E 生产预检 fail-closed 与供应商原始文件字节校验（2026-12-16）

复核现有G2执行计划器：`APPROVED_TOLERANCE_POLICIES`为空；生产请求必须使用approved并登记的policy_id/version；source SHA必须解析到冻结G0原生CAD归档；诊断计划固定`production_ready=false`、`generator_invoked=false`并包含`NO_APPROVED_TOLERANCE_POLICY`和`SUPPLIER_DOCUMENT_NOT_VERIFIED`阻断项。seed23原始几何缺少原始CAD provenance时，G1 boundary bridge仍抛出`MissingProvenanceError`。四项跨门测试已加入`test_g2_13e_fail_closed.py`。

发现并修复G2-05供应商证据侧车的信任缺口：旧实现只检查URI前缀与64位SHA格式，没有看到原始文件字节，元数据可能被误判为vendor PASS。现在`assess_fabrication_request`与generation binding要求调用方通过可信文件解析器传入非空原始文件bytes，适配器独立重算SHA-256并与`source_document_sha256`精确比较；缺失字节或哈希不匹配均NOT VERIFIED。新增metadata-only和tampered-bytes两项测试。合成PDF只用于单元测试，不是真实供应商文件；字节一致性也不等于供应商真实性。当前尚无可信`nss-asset://`解析器和真实供应商文件。

CI待执行：`python -m unittest research.g2_chatgpt.test_g2_13e_fail_closed research.g2_chatgpt.test_fabrication_binding -v`，并以当前PR #70 Governance CI为最终证据。没有调用G0 generator、没有重测ABCDE、没有修改G1 schema。G2总体NOT VERIFIED；seed23原始CAD、真实供应商文件/解析器及九项容差正式批准仍是外部阻断；G3 BLOCKED。


## 34. G2-13F 最终生产就绪矩阵（2026-12-16）

CI基线：`db4fcc862da51616ecae8ac5b0da800c18160380`，GitHub Actions Governance run #49771765715 PASS。G2桥接/固定G2-11/G2-12诊断测试127项（126通过、1项可选artifact ZIP本地包测试跳过）；治理测试30/30；G1 schema、恢复、治理完整性与署名覆盖通过（56份具名日志覆盖145路径）。本轮CI执行既有固定诊断生成矩阵，没有新的seed sweep、ABCDE重生成或正式120m²视觉验收。

最终裁定：G0 PASS冻结，G1 Engine Port v1.0 PASS冻结；G2软件侧来源/容差/vendor fail-closed与原始供应商文件bytes SHA校验PASS；但G2生产仍NOT VERIFIED。阻断项仅保留真实外部输入：A-120m2-seed23原始CAD/同批manifest；供应商签发的荒料/加工规格与原始文件bytes；可信`nss-asset://`解析器；九项生产容差的正式证据批准。G3 BLOCKED。

后续只在收到上述资料后执行定点来源绑定、供应商原始文件校验及容差审批，不重复G0/ABCDE，不用seed1022或M9-07替代。


## 35. G2-14 manifest-pinned nss-asset resolver core（2026-12-16）

实现文件：`research/g2_chatgpt/vendor_asset_resolver.py`；fabrication preflight接入：`research/g2_chatgpt/fabrication_binding.py`。测试：`test_vendor_asset_resolver.py`（13项安全测试）及`test_fabrication_binding.py`（新增3项解析器集成测试）。

Resolver要求host配置提供可信的asset-manifest SHA-256 pin；只接受manifest中精确登记的canonical `nss-asset://` URI、asset kind、相对路径与SHA。拒绝网络/file URI、credentials/port/query/fragment、百分号编码、路径穿越、symlink、重复URI/JSON key、空/非普通文件、超限文件及字节哈希不一致。文件读取后重新计算SHA-256。供应商fabrication gate直接使用resolver返回的原始bytes；解析失败保留`NOT VERIFIED`和稳定错误码。SHA证明字节身份，不证明供应商签发真实性或规格内容正确。

CI #49788069204 SUCCESS（代码/测试head `2c6db1af6d826036a4cfb52a8a893ecc0118ac28`）：G2 143项测试（142通过、1项因四份历史Actions ZIP未vendor进repo而可选跳过）；治理测试30/30；G1 schema、恢复、治理完整性通过；署名58份具名更新日志覆盖152个变更路径。首轮#49787350973的代码测试143项全部通过，唯一失败为新增文件缺少署名日志；已补日志并在#49788069204复跑全套CI通过。

范围边界：这是通用manifest-pinned resolver core，不代表真实APP资产库/manifest已配置，也不代表真实供应商规格已取得/验证。没有改G0、G1 v1.0 schema或四个固定CAD fixture；CI按既有工作流重跑固定G2-11/G2-12诊断生成矩阵，没有新的seed sweep、ABCDE重生成或正式120m²视觉验收。G2生产仍NOT VERIFIED；G3 BLOCKED。

下一步G2-15：将同一资产注册机制扩展到`asset_kind=source_cad`，按原始source SHA解析任意用户CAD并绑定G0执行预检；保持固定fixture allowlist、G0/G1冻结资产与G1 v1.0不变。生产闭环仍需seed23原始CAD、供应商真实规格及九项容差批准。


## 36. G2-15 source_cad 内容寻址解析与 G0 preflight 接入（2026-12-16）

新增`NSSAssetResolver.resolve_asset_by_sha256(expected_sha256, expected_asset_kind)`与`resolve_bytes_by_sha256`。只有唯一、已登记且`asset_kind=source_cad`的精确SHA匹配才可返回；未知SHA、错误类型、同一SHA多URI歧义均拒绝。资产文件仍经manifest pin、路径约束和实际字节SHA校验。

G0执行预检新增可选`source_asset_resolver`，并扩展`resolve_source_asset`、`read_source_asset_bytes`与`plan_g0_execution`。调用方显式提供managed resolver时，它是权威来源：失败不回退到冻结G0归档fixture；不提供resolver时，既有冻结归档解析行为保持不变。G0预检返回托管资产URI、类型、SHA、media type和字节长度；原始字节读取再次确认SHA。**本工作包仅完成来源字节解析和preflight绑定，不实现任意DXF实体解析、不重建通用G1边界、不调用G0铺装生成器。**

新增3项resolver测试、4项G0 preflight测试。CI #49789643718 SUCCESS（代码/测试head `ecf935db84220eb614f418e4be511fc0d7af3109`）：G2 150项测试（149通过、1项因四份历史Actions ZIP未vendor进repo而可选跳过）；治理30/30；G1 schema、恢复、治理完整性通过；署名60份具名日志覆盖157个变更路径。CI仍执行既有固定G2-11/G2-12诊断生成矩阵；本工作包没有新的seed sweep、ABCDE重生成或正式120m²视觉验收。

范围边界：真实APP资产库/manifest pin尚未连接；原始seed23 CAD及同批manifest未找回；真实供应商规格书/原始字节缺失；九项生产容差未批准。G2生产仍NOT VERIFIED，G3 BLOCKED。

下一步G2-16：通用原生DXF读取与G1来源映射。优先建立对LINE/ARC/CIRCLE/LWPOLYLINE bulge/SPLINE/ELLIPSE（按实际支持范围）的原始实体、句柄、参数域、闭合外环、孔洞和归一化分段映射；独立重开原始CAD校验SHA；不支持/歧义/开环/自交/重复拓扑必须fail-closed。保持G0生成器、四个固定诊断fixture和G1 v1.0 schema不变。


## 35. G2-16 通用原生 DXF 读取与来源映射（2026-12-16）

状态：DONE / DIAGNOSTIC PASS。基线CI #49793181191，head `9d0a9834431274fcba8160db1ecc009e301ff5db`；G2 150项（149通过、1项可选不可变归档ZIP测试跳过），治理30/30，G1 schema、recovery、governance、署名检查通过。

实现位于 `research/g2_chatgpt/source_cad_ingestion.py`，worker接入 `native_boundary_runtime.py`。通过managed source_cad精确SHA解析原始字节，支持LINE/ARC/CIRCLE/ELLIPSE/SPLINE及2D POLYLINE/LWPOLYLINE bulge；重建单一连通闭合外环与可选孔洞，生成source entity/span和归一化segment完整映射，覆盖原生参数域并复核曲线弦误差；worker重新打开原始字节独立重算来源映射。测试覆盖单位转换、unitless显式比例、开口/自交/不支持实体拒绝、实体选择、来源字节篡改、缺少resolver、变换与端点篡改。

明确边界：只支持一个连通外环及其包含孔洞；多个不连通外环、3D实体及未支持DXF实体均不猜测，失败关闭。本任务不调用G0生成器、不修改G0/G1 v1.0、不重跑ABCDE、不批准生产容差。G2生产仍NOT VERIFIED；G3 BLOCKED。

下一步G2-17：通用managed CAD单次G0生成和实际G1结果转换，仍须保留冻结G0/G1和生产fail-closed门。
