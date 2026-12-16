# G2-03 生产精度与有效边政策证据矩阵
日期：2026-12-16
执行端：ChatGPT / Chat
状态：**DONE / PASS（候选证据包完成）；生产政策仍 NOT APPROVED。**

## 1. 范围与保护边界

本工作包只整理 G0 已有精度证据、对已存几何进行只读敏感性复算，并确定 G1 请求中九个 tolerance 字段的候选语义。**未调用 G0 生成器、未生成任何新铺装、未重测 ABCDE、未修改 G0 几何/报告/DXF。**

完整机器结果：`development/records/G2-CHATGPT/G2-03-EFFECTIVE-EDGE-SENSITIVITY.json`。
候选政策：`research/g2_chatgpt/precision-candidate-evidence.json`。

CI Run #49712609867：19/19 G2 regression tests PASS；30/30 governance tests PASS；G1 schema、governance integrity、recovery integrity、named attribution 均 PASS。

## 2. 九项候选值

| G1 字段 | 候选值 | 证据 | 限制/状态 |
|---|---:|---|---|
| coordinate_snap_grid_mm | 0.000001 mm | G0-GROWTH 单个 DXF noding fixture | 仅诊断 noding 证据；canonical topology 不全局吸附，diagnostic_only |
| endpoint_join_tolerance_mm | 0.0000001 mm | G0 native curve join | 源曲线端点候选；尚非任意 G1 运行时节点连接批准值 |
| curve_approximation_chord_error_mm | 0.01 mm | G2-04 四份原始 CAD 独立 257 点回读 | 最大实测弦差 0.0099683643 mm；固定 CAD 样本，仍为 candidate |
| closure_tolerance_mm | 0.000001 mm | G0 boundary drift / seam readback | 固定 fixture 候选；需生产运行时回读 |
| intersection_tolerance_mm | 0.000001 mm | 120m² A + ARC/SPLINE/bulge/hole 五份固定网络的非邻接边 dwithin 审计 | 1e-6mm 档零非邻接近接；不保证任意 CAD |
| area_conservation_tolerance_mm2 | 0.00001 mm² | G0 regions.py local-pass gate | 仍需产品运行时/生产规模证据 |
| semantic_edge_angle_threshold_deg | 0.15° | 修正后的 12 组 full-factorial 敏感性复算 | 在固定样本上表现最佳；candidate only |
| semantic_edge_merge_window_mm | 140 mm | 修正后的 12 组 full-factorial 敏感性复算 | 在固定样本上表现最佳；candidate only |
| minimum_seam_length_mm | 0.01 mm | 五份固定网络完整共享缝长度审计 | 仅数值退化底线，不是视觉短缝阈值 |

所有九项仍为候选政策；不得复制为 production request 默认值。

## 3. 历史敏感性报告的纠正

旧脚本 `development/records/G0-LIVE-REGION/edge_policy_sensitivity.py` 在导入 `ring_edges` 后，只修改 `semantic_geometry.DEFAULT_*`，没有同步修改 `ring_edges.WINDOW` / `ring_edges.TURN` 已缓存的模块级变量。因此，旧六组直方图完全一致**不能作为有效敏感性证据**。G0 历史文件保持只读；G2 新建独立复算器修正该问题。

新复算器 `research/g2_chatgpt/recompute_edge_sensitivity.py` 对实际使用的模块级阈值和 semantic_geometry defaults 同步赋值、逐组记录生效值，最后恢复原值。它先从不可变 G0 edge geometry 重建面一次，再对同一批 polygon 复算，不运行生成器。

测试范围共 10 份已存几何：G0 已有 A seed23 的 120m²（761 faces）、61m²（389 faces），以及 ARC/SPLINE/bulge/hole 四类 corrected 与 solved 共 8 份。12 组 full-factorial 参数为角度 0.10° / 0.15° / 0.20° × 窗口 100 / 120 / 140 / 160 mm。

## 4. 有效边的两套 G0 指标必须分开

G0 report 同时保存 `effective_edges`（GradeClassifier 分级测量指标）与 `circular_edges`（`AB-VISUAL-RESTORE/ring_edges.py::count` 的凸转折语义计数，使用 angle/window 参数）。二者不是同一指标。

G1 的 `genuine_effective_edge_count` 现在明确映射到 **G0 `circular_edges`**，而不是 GradeClassifier `effective_edges`。缺少 `circular_edges` 时适配器硬拒绝，不回退到另一套计数。G1 schema 的 5–8 硬门不变。

在基准 0.15° / 140mm 下，复算与 G0 已存 report 的 `circular_edges` 直方图逐项完全一致：

| 已验收 A 样板 | faces | circular_edges 直方图 | GradeClassifier effective_edges 直方图 |
|---|---:|---|---|
| 120m² A seed23 | 761 | 5:64 / 6:162 / 7:207 / 8:328 | 5:58 / 6:152 / 7:191 / 8:360 |
| 61m² A seed23 | 389 | 5:35 / 6:81 / 7:110 / 8:163 | 5:34 / 6:77 / 7:104 / 8:174 |

## 5. 12 组阈值敏感性结论

基准候选 0.15° / 140mm：120m² A 的 761/761 块、61m² A 的 389/389 块均在 5–8 边；ARC、SPLINE、hole 的 corrected/solved 样本在 5–8 边；solved bulge 最大 8 边。原始 corrected bulge 保留一个 9 边例外（face id 10），不 clamp、不减计、不升级为 PASS。

该候选在 10 份固定几何上只有这一个已知九边例外。其他 11 组候选的硬门违规面数量依次为：711, 408, 5, 17, 699, 405, 17, 695, 400, 2, 17（角度/窗口完整对应见机器 JSON）。因此 0.15° / 140mm 是当前固定证据范围内的唯一优先候选，但仍不是生产批准值。

## 6. 新增两个数值字段的语义

### intersection_tolerance_mm = 0.000001
使用 Shapely STRtree 的精确 `dwithin` 查询，排除共享规范端点的相邻边对，统计 1e-6 / 1e-5 / 1e-4 / 1e-3 mm 近距。五份固定网络在 1e-6mm 与 1e-5mm 档均无非邻接近接。该证据只支持候选值，不构成任意 CAD 数学保证。

### minimum_seam_length_mm = 0.01
定义为两个交汇节点之间完整共享 seam 对象的数值退化底线，不是 PL 内部每个 chord 的长度门槛，也不是视觉短缝合格标准。五份固定网络的最短完整共享缝均远大于 0.01mm；视觉短线、碎线和局部短缝仍由独立形态质量门负责。

## 7. 决定与后续

G2-03 作为候选证据包完成；九项字段都有候选值或明确操作语义，但 `precision-candidate-evidence.json` 整体仍为 `candidate_not_approved`。不把候选值写入 production request。G2-05 继续完成真实厂家/原料规格请求绑定；G2-06 做整体集成回归。完成前 G2 整体仍 NOT VERIFIED，Codex 的 G3 核心实现尚未放行。
