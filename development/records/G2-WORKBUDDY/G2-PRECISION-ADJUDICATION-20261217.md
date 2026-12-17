# 九项生产精度容差技术裁定（G2，2026-12-17）

执行端：WorkBuddy / WorkBuddy Windows。会话：NSS-WB-20261217-G2-FINAL。
依据：Issue #61 用户裁定（2026-12-17）、G1 GEOMETRY-CONTRACT、总纲 §14.1。
批准政策：`research/g2_chatgpt/precision-approved-policy.json`（NSS-G2-PRECISION-APPROVED / 1.0.0 / approved）。
候选来源：`research/g2_chatgpt/precision-candidate-evidence.json`（NSS-G2-PRECISION-CANDIDATES-20261216 / 0.1.0 / candidate_not_approved）。

## 裁定原则
把九项已在 G2 诊断阶段反复实测、且是唯一保持几何硬门的候选值，正式批准为版本化生产政策。**值不变、硬门不变、不编造、不放宽。** 每项批准都有可追溯证据；证据不足项如实标注，不晋升。

## 逐项裁定

| 字段 | 批准值 | 依据（实测） | 结论 |
|---|---:|---|---|
| coordinate_snap_grid_mm | 1e-6 | G2 规范拓扑用精确端点同一性、不全局吸附；该值是 G0-GROWTH DXF noding 记录网格 | 批准为规范吸附网格记录值，不作用于 G1 拓扑 |
| endpoint_join_tolerance_mm | 1e-7 | G2-04 四份原始 CAD 257 点回读，端点误差 max 2.73e-12mm | 批准，远低于实测误差 |
| curve_approximation_chord_error_mm | 0.01 | G2-04 max 0.0099683643mm；G2-13C max 0.004945567mm；G2-12 优化请求弦差 ≤0.005mm | 批准，不放宽 |
| closure_tolerance_mm | 1e-6 | 120m² A seed23 回读 boundary drift ≤1e-6mm、coverage/overlap ≤1e-3mm² | 批准 |
| intersection_tolerance_mm | 1e-6 | 五份固定网络 STRtree dwithin，1e-6mm 档非邻接边对为 0 | 批准 |
| area_conservation_tolerance_mm2 | 1e-5 | G0 regions.py local-pass；四夹具与 120m² 面积误差 0 | 批准为守恒残差上限 |
| semantic_edge_angle_threshold_deg | 0.15 | 12 组 full-factorial（10 份不可变几何）唯一保持 5–8 硬门的候选 | 批准 |
| semantic_edge_merge_window_mm | 140 | 同上，与 0.15° 组合为唯一保持 5–8 硬门 | 批准，不提高 |
| minimum_seam_length_mm | 0.01 | 五份固定网络完整共享缝长度远超该数值退化底线 | 批准为数值退化底线，非视觉短缝阈值 |

## 敏感性关键证据
- 120m² A（761 面）圆转折边直方图 5:64/6:162/7:207/8:328，61m² A（389 面）5:35/6:81/7:110/8:163，与归档 report 的 circular_edges 完全一致，全部 5–8 边。
- 其余 11 组阈值组合的硬门违规面数：711/408/5/17/699/405/17/695/400/2/17，0.15°/140mm 与 0.20°/140mm（违规 2）为最优区间；0.15°/140mm 因与已验收 G0 原口径一致被选为批准值。
- 原始 bulge 诊断样本 face id 10 为 9 边：如实保留为不可晋升，不 clamp、不减计、不改阈值。

## 有效边口径
G1 `genuine_effective_edge_count` 映射 G0 `stones[].circular_edges`（凸转折语义计数，0.15°/140mm），缺失即拒绝，不回退到 GradeClassifier 的 `effective_edges`。二者不可互换。

## 裁定结论
九项生产精度容差正式批准为 v1.0，可用于生产请求；批准的是数值政策本身，不批准任何具体 CAD 来源、厂家荒料或加工运行。几何、视觉、加工、施工图各门仍独立按运行评估。批准不降低总纲任何硬性要求。

## 复现命令
```
python -m unittest research.g2_chatgpt.test_user_declared_input -v
python research/g2_chatgpt/...  # precision_release.load_approved_policy()
```
