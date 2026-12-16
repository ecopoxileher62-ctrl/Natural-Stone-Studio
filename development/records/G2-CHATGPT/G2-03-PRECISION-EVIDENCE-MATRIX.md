# G2-03 生产精度与有效边政策证据矩阵（更新）
日期：2026-12-16
执行端：ChatGPT / Chat
状态：**IN PROGRESS — 九项候选值/语义均已形成；生产政策尚未批准。**

## 1. 已有证据与新增固定几何敏感性

此前静态证据审计由 CI Run #49710384342 通过（12/12 G2 tests）。G2-04 又通过 Run #49711005491，对四份原始 CAD 曲线输入做了独立 257 点回读。两轮均不运行铺装生成器。

## 2. 九项 tolerance 候选

| G1 字段 | 候选值 | 依据 | 限制 |
|---|---:|---|---|
| coordinate_snap_grid_mm | 0.000001 mm | G0-GROWTH 单个 DXF noding fixture | 仅诊断 noding 证据；生产拓扑仍优先精确坐标，不全局吸附 |
| endpoint_join_tolerance_mm | 0.0000001 mm | G0 原生曲线连接 | 源曲线端点候选，不等于所有生产节点连接 |
| curve_approximation_chord_error_mm | 0.01 mm | G2-04 四类原始 CAD 独立复测 | 四个固定 fixture，不代表任意 CAD |
| closure_tolerance_mm | 0.000001 mm | G0 boundary wall drift / seam readback | 固定 fixture 的候选值 |
| intersection_tolerance_mm | 0.000001 mm | G2-03 五份固定几何非邻接边近距审计 | 仅固定样本无误判，不代表任意 CAD |
| area_conservation_tolerance_mm2 | 0.00001 mm² | G0 regions.py local-pass gate | 仍需产品规模/运行时验证 |
| semantic_edge_angle_threshold_deg | 0.15° | 六组历史敏感性测试 | 八份固定 CAD 样本直方图完全一致 |
| semantic_edge_merge_window_mm | 140 mm | 六组历史敏感性测试 | 八份固定 CAD 样本直方图完全一致 |
| minimum_seam_length_mm | 0.01 mm | G2-03 五份固定几何完整共享缝长度审计 | 仅作为数值退化底线，不是视觉短缝阈值 |

## 3. 两项新增候选的语义

### intersection_tolerance_mm = 0.000001

G2-03 对既有 120m² A seed23 网络和 ARC/SPLINE/bulge/hole 四份固定 CAD 网络执行非邻接边近距审计：
- 仅比较不共享规范端点节点的边对；
- 统计 1e-6、1e-5、1e-4、1e-3 mm 各档近距边对；
- 1e-6 mm 档没有非邻接近接/交叉误判。

该数值仍是候选；不能推广成所有任意 CAD 的数学保证。

### minimum_seam_length_mm = 0.01

定义为**完整共享缝对象（两个交汇节点之间的整条 seam）**的数值退化底线，而不是 polyline 内部每个 chord 的长度门槛，也不是视觉短缝的合格标准。

G2-03 对五份固定几何统计完整共享缝长度，确认全部大于 0.01mm。视觉上避免短线、碎线和局部短缝仍由独立形态质量门负责，不能用 0.01mm 代替。

## 4. 有效边硬门保持不变

G1 schema 仍为 5–8。六组历史阈值候选在八份存档 CAD geometry 上 histogram 完全一致；原始 bulge 的一个九边例外在六组候选下都保持 9，solved bulge 最大 8。G2 不 clamp、不重计、不改 schema、不把九边例外升级为 PASS。

## 5. 生产状态

机器可读候选：`research/g2_chatgpt/precision-candidate-evidence.json`。

九项现均有候选数值或明确语义，但整体状态仍为 `candidate_not_approved`。原因：
- 证据只覆盖当前归档的 120m² 和四类 CAD fixture；
- 尚未在产品生产运行时/任意客户 CAD 上验证；
- G2-06 综合回归尚未完成。

因此本轮不将候选值复制进 production request；G1 example 的 fixture-only tolerance 仍不得作为生产默认值。
