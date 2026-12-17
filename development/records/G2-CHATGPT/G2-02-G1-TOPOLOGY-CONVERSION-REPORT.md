# G2-02 G0→G1 规范拓扑转换报告
日期：2026-12-16
执行端：ChatGPT / Chat
分支：chatgpt/g2-core-20261216
代码提交：242ff80cc6e8c13e666ac1706fa34dbf912cefb7
验证：GitHub Actions Run #49709483376 — **SUCCESS**
状态：**G2-02 PASS（诊断适配范围）；G2 整体 NOT VERIFIED。**

## 1. 验证目的与边界

验证 G0 已归档铺装输出能否被无损转换为 G1 Engine Port v1.0 的规范拓扑对象：
- Node
- Seam（唯一共享缝）
- BoundarySegment
- Face
- Adjacency

不运行 G0 generator，不重生成 120m²，不学习或比较 ABCDE，不改变任何 G0 归档几何/报告/DXF。

## 2. 输入与来源边界

核心输入：
- `development/records/G0-FIVE-JUNCTIONS/large/A-120m2-seed23-geometry.json`
- `development/records/G0-FIVE-JUNCTIONS/large/A-120m2-seed23-report.json`

该 G0 geometry JSON 缺少原始 CAD source_entities/source_spans/input_sha256。为验证 G1 完整请求/结果合同，本轮增加单独文件：
- `research/g2_chatgpt/fixtures/A-120m2-synthetic-rectangle-boundary.json`

它是**合成诊断来源夹具**，只代表已归档样板的矩形边界，不是原始用户 CAD，也不声称恢复了原始 CAD 句柄。所有输出都标记 diagnostic-only，禁止作为生产来源溯源证据。

## 3. G1 规范拓扑结果

| 对象 | 数量 | 语义验证 |
|---|---:|---|
| Nodes | 1524 | 唯一 ID；每个节点 incident_seam_ids 与实际 seam 端点一致 |
| Seams | 2177 | 每条 seam 一个唯一 ID；恰好两个相邻 face；双侧方向相反 |
| BoundarySegments | 107 | 每段仅归属一个 face；绑定唯一 source_mapping_id |
| Faces | 761 | 每个面有闭合有序 boundary_uses；面积与 grade 汇总守恒 |
| Adjacency | 2177 | 与共享 seam 一一对应，无缺失或多余记录 |

规范节点由 G0 端点精确 XY 坐标生成，不使用已发现存在复用冲突的 legacy node IDs 760/761，不做坐标吸附或移动。

G1 result schema 通过；附加语义检查通过：
- seam references：每条 seam 恰好两次，方向分别为 +1/-1；
- boundary references：每条 boundary segment 恰好一次，face ID 与 incident_face_id 一致；
- adjacency：每条 seam 恰好一个 adjacency record；
- node incidence：incident_seam_ids 与 seam start/end node 反查一致；
- face area sum 与 region_area_mm2 一致；
- P/M/S grade area sum 与总面积一致，grade ratios 合计 1。

## 4. QA 状态（刻意不升级）

由于本结果来自 G0 归档输出适配，而不是产品生产运行时；且 source boundary 是 synthetic diagnostic fixture、tolerance policy 仍是 fixture-only、没有真实厂家 stock input：
- design QA：NOT VERIFIED
- fabrication QA：NOT VERIFIED
- delivery QA：NOT VERIFIED

结果 diagnostics 明确记录：
- ARCHIVED_G0_OUTPUT_ADAPTED_NOT_REGENERATED
- SYNTHETIC_SOURCE_BOUNDARY_FIXTURE
- FIXTURE_ONLY_TOLERANCE_POLICY

这不是视觉、加工或交付验收。

## 5. CI 证据

GitHub Actions Run #49709483376：
- G1 schema validator：PASS。
- G2 bridge regression：7/7 PASS。
- G0 120m² topology / provenance negative tests：PASS。
- Existing ARC/SPLINE/bulge/hole boundary request mapping：PASS。
- G1 diagnostic result schema + cross-object topology semantics：PASS。
- Governance integrity：PASS。
- Recovery integrity：PASS。
- Governance unit tests：30/30 PASS。
- Named update attribution：6 logs / 20 changed paths PASS。
- Workflow overall：SUCCESS。

## 6. 尚未完成

- 原始用户 CAD 的真实 source asset / entity handle / span provenance 端到端回读：G2-04。
- Native ARC/ELLIPSE/SPLINE 实际重新求值与每段 chord error：G2-04。
- 九个生产 tolerance values 的证据化政策：G2-03。
- 真实厂家 stock_specs 与二维加工输入绑定：G2-05。
- 生产引擎实际 runtime，而非 archive adapter：后续 G3。
- 完整视觉、施工、厂家加工和交付验收：后续 G4/G5。

G2-02 通过只说明 G0 归档拓扑能够转换为 G1 诊断结果。G2 整体仍 NOT VERIFIED。


## 7. G2-03 后续计数口径修正（2026-12-16）

G2-03 复核发现 G0 report 有两套不同字段：`effective_edges`（GradeClassifier 分级测量）与 `circular_edges`（按凸转折 angle/window 规则计数）。G1 `genuine_effective_edge_count` 对应后者，因为 G1 精度合同显式定义了语义转折阈值和合并窗口。

诊断适配器后续版本已修正为：`genuine_effective_edge_count = G0 stones[].circular_edges`；缺少 `circular_edges` 时拒绝，不回退到 GradeClassifier `effective_edges`；适配器版本升至 0.2.1。G2 regression 验证 761 个 face 的逐块字段与 G0 `circular_edges` 一致，并验证两种 G0 计数不可互换。

这项修正不改变 G2-02 的拓扑对象数量/语义结果；G2-02 仍是归档输出的 diagnostic adapter，不代表生产 runtime、视觉、加工或交付 PASS。对应完整回归：CI Run #49712609867（19/19 G2 tests，30/30 governance tests）。
