# G2-03 生产精度与有效边政策证据矩阵
日期：2026-12-16
执行端：ChatGPT / Chat
状态：**IN PROGRESS — 候选证据整理完成；生产政策尚未批准。**

## 1. 范围

本工作包只审计 G0 已存在的精度常数、固定 CAD 样本敏感性记录和 G1 硬门，不运行生成器、不生成 A–E 新铺装、不修改形态、不改变有效边门槛。

G1《Geometry Contract》要求 9 个精度字段有明确口径、来源和回归证据；G1 当前请求示例中的 tolerance values 明确是 fixture-only，不是生产默认值。

## 2. 九项 tolerance 字段证据

| G1 字段 | 历史候选值 | 证据 | 当前判定 |
|---|---:|---|---|
| coordinate_snap_grid_mm | 0.000001 mm | G0-GROWTH 6m² DXF noding precision fixture | 仅单样本诊断，不得作为全局吸附 |
| endpoint_join_tolerance_mm | 0.0000001 mm | G0-LIVE-REGION native.py / CURVES.md | 候选；原生源曲线端点，不等于所有生产节点连接 |
| curve_approximation_chord_error_mm | 0.01 mm | G0 原生曲线采样及独立 257 点回读 | 候选；G2-04 仍需本端重新测量 |
| closure_tolerance_mm | 0.000001 mm | G0 regions.py wall drift、独立 seam contact readback | 候选；尚未做目标 CAD 全流程验收 |
| intersection_tolerance_mm | 未定 | 现有实现使用几何 validity/intersection predicate，无独立毫米阈值 | **未解决** |
| area_conservation_tolerance_mm2 | 0.00001 mm² | G0 regions.py local-pass threshold | 候选；需生产规模与 CAD 回读证据 |
| semantic_edge_angle_threshold_deg | 0.15° | G0 ring_edges.py；六组固定样本敏感性记录 | 候选 |
| semantic_edge_merge_window_mm | 140 mm | G0 ring_edges.py；100/120/140/160mm 敏感性记录 | 候选 |
| minimum_seam_length_mm | 未定 | G0 未找到独立的 seam-segment minimum | **未解决** |

另有三个不能混用的辅助量：
- source mapping projection EPS = 0.00002 mm：只用于将边界采样点投影/绑定到原生源曲线；
- source interval gap tolerance = 1e-9：无量纲参数域间隙；
- coarse outline sampling = 6 mm：只用于初始定位/分区，不是最终曲线误差。

## 3. 有效边敏感性：复用固定证据，不重新生成

`edge_policy_sensitivity.json` 已记录 6 组候选参数：
- (140mm, 0.15°)、(140mm, 0.10°)、(140mm, 0.20°)
- (120mm, 0.15°)、(160mm, 0.15°)、(100mm, 0.15°)

在 8 份已存 CAD geometry（ARC、bulge、hole、SPLINE 原始及 solved）上，六组候选的每类有效边 histogram 完全一致。

特别记录：
- 原始 bulge 固定样本：第 10 面为 9 条有效边；六组候选全部保持 9，不因调整 0.1/0.15/0.2° 或 100/120/140/160mm 而消失。
- 已保存的 solved bulge：最大 8 条；六组候选全部保持一致。
- 因此不能通过改阈值“消除”原始 9 边例外，也不能把 9 改写为 8。

G1 schema 仍明确要求 genuine_effective_edge_count 为 5–8。G2 不修改 schema、不降低硬门、不夹断统计。历史九边例外保留原几何与原始记录，但不作为符合当前生产 5–8 硬门的 PASS 结果。

## 4. 生产候选与未决项

机器可读候选清单：
`research/g2_chatgpt/precision-candidate-evidence.json`

当前结论：
- 7 项有历史候选数值，但证据范围有限；
- 2 项（intersection_tolerance_mm、minimum_seam_length_mm）没有足够依据，保持 null / unresolved；
- 所有候选均为 candidate，production_approved=false；
- 不得将候选值复制到正式生产 request；
- 不得把 G1 example 的 fixture-only tolerance 当作默认值。

## 5. 回归验证

本轮新增的静态证据审计检查：
1. 六组语义边阈值组合及八份存档样本的 histogram 一致性；
2. 原始 bulge 9 边例外不被阈值篡改；
3. G1 schema 5–8 硬门保持不变，9 明确被拒绝；
4. G0 native / regions 精度常数与文字证据一致；
5. 1e-6 DXF noding 仅被标记为单样本诊断证据。

所有检查只读取固定文件；没有运行铺装生成器。

## 6. 放行状态

G2-03 尚未 PASS。原因不是形态或生成器不稳定，而是生产容差合同仍缺两个独立数值依据，且其余候选还需要 G2-04 的原生曲线独立复测。G2 overall 继续 NOT VERIFIED。


## 7. CI / G2-04 增补证据

- Static precision evidence audit: GitHub Actions Run #49710384342 — SUCCESS (12 G2 tests).
- Native CAD re-evaluation: Run #49711005491 — SUCCESS (13 G2 tests; 30 governance tests; full workflow PASS).
- 四份原始 DXF 均从 `G0-LIVE-REGION/curves.zip` 原样提取，SHA-256 与 `curve-members.json` 及 geometry.input_sha256 完全匹配。
- 257 点/边界段独立测量：ARC 0.0099683643mm、bulge 0.0099124184mm、hole 0.0099347315mm、SPLINE 0.0074296185mm；最大端点偏差 2.73e-12mm。
- 0.01mm 仍是候选值而非生产批准值；四份固定样本不能证明任意客户 CAD 均满足。
