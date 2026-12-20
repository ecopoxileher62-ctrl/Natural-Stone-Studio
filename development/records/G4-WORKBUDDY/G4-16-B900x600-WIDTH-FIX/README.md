# G4-16 · B 900×600 最小有效宽修复

- 时间：2026-12-20 23:56 UTC+08:00
- 执行者：WorkBuddy｜开发端：WorkBuddy Windows｜实例：user-80593722-a94b-49c4-964b-e43f9cda42df
- 分支：`workbuddy/g4-stock-size-seam-20261219`（草稿 PR #102）｜基线：`b0da2862b8ee6934792a3a24a20500a21600c30e`
- 关联 Issue #95 / #100｜任务：G4 第 1 项（B 风格 900×600 窄板 / 有效边不足）

## 结论（先给结果）

B 900×600 seed 43 从 **15 处质量门违规**修到 **0 处**，local_pass=true，P/M/S 面积过门，原生边界、交点、DXF 围合回读全部通过。这是 G4-15 / MATRIX.md 中唯一未通过的组（"几何门未通过，未取得可交付 DXF"），现已补齐。

## 根因（以实测为准）

冻结质量门用 `effective_width_mm = 石板面积 / 长边`。B 900×600 共 934 块，原图面积分位里有小到 16614 mm² 的板；在有限长边下其有效宽只有 165–199 mm，低于 200 mm 硬门。基线 15 处违规中：

- 12 块是 5 边、aspect 1.03–1.14、裁切通过的近方形小板，唯一问题是有效宽不足；
- 3 块是 4 有效边（id 33 / 241 / 647），其中 id 241 宽 171.24 mm 即交接点名的石板。

布局 solve 里已有 `thin = min(0, area − length×229mm)` 约束，本应保证有效宽 ≥229 mm，但权重仅 25，被 clearance / aspect / 面积目标等项压制，小格停留在其目标面积附近而达不到宽度门。

## 修复

只改 G2 两处，冻结几何、门、节点、曲率、精确旋转裁切与 DXF 回读标准均未改：

- `research/g2_chatgpt/planar_speed.py`：`optimize()` 新增可选参数 `thin_weight`，默认 None→25（冻结目标不变）；调用方要求时提高该项的 loss 与梯度权重。
- `research/g2_chatgpt/reference_partition.py`：仅当 `style == "B"` 时以 `thin_weight=100` 调用 solve，把有效宽门在布局阶段强制满足。面积仍由同一次 solve 在相邻板间重新分配，P/M/S 面积份额与完整门集在最终几何上照常测量。可用 `NSS_B_THIN_WEIGHT` 覆盖（默认 100，仅运维用）。

## 为什么不用别的方法（实验上限内）

| 方法 | 实测结果 | 结论 |
|---|---|---|
| 抬高最小 target 面积 floor=42000 / 48000 mm² | 违规 15→12，剩 165–188 mm 板无效 | target→实际面积传递弱，不采纳 |
| 提高 B 的 area_weight=0.5 / 1.0 | 违规升到 17，出现新窄板 | 破坏接缝咬合，不采纳 |
| 事后合并窄板到邻居 | 仅 7/16 过门，其余合并后 aspect/边数超限 | 不采纳 |
| 提高 joint 接缝宽度评分权重=20 | 违规 15，无变化 | 接缝形状无法改变有效宽，不采纳 |
| **提高布局 thin 约束权重=100** | **违规 15→0，70 s** | **采纳** |

实验均为单 seed 43、同一份 120 m² 源，失败样本与测量保存在 `replays/`。

## 验证（真实 Windows 生成，试用包自带 Python 3.12.10 + shapely 2.1.2）

入口：`planar_worker.generate`（应用真实入口，无 Qt 的 `run_engine` 同引擎同门）。种子恢复关闭以对照 seed 43，恢复打开验证产品路径。

| 规格 | 种子 | 结果 | 违规 | P/M/S 面积 | 备注 |
|---|---|---|---|---|---|
| B 900×600 | 43 | 通过 | 15 → **0** | 0.316 / 0.541 / 0.143（过门） | 本次修复 |
| B 1500×1000 | 43 | 通过 | 0 | 0.352 / 0.503 / 0.145（过门） | 无回归 |
| B 1200×1200 | 43→44 | 通过 | 0（seed 44） | 见 regression harness | 43 有 2 处大板裁切失败，恢复 44 通过；与 25 权重同条件，非本次回归 |

B 900×600 修复后完整门（见 `replays/fixed/report.json`）：

- `local_pass=true`，`violations=[]`，`production_released`（诊断样板仍 False，符合 G4 冻结要求）
- `native_entities=1`，`native_unchanged=true`，`contacts=117`，`max_contact_mm=0.0`，`chord_limit_mm=0.01`
- `cad_faces=934`，`cad_delta_mm2=0.0`，`cad_fragments=0`，`area_error_mm2=0.0`，`overlap≈1.5e-8`，`wall_drift_mm=0.0`
- `junctions`：four=[], near=[], intersections=[], minimum_spacing=0.462 mm, ok=true
- 有效宽最小值从 167.8 mm 抬过 200 mm 门；石板数 934 未变

## 复现脚本

本目录 `scripts/` 下的 `_run_b900.py` / `_run_case2.py` / `_diag_*.py` 为本轮验证脚本，保留以便下一端复现；正式回归仍以仓库 `application/benchmark_perf01.py` 与 `planar_worker.generate` 为准。运行脚本需把仓库源码与冻结 records 置于 sys.path 最前、并使用试用包自带 Python（含 `natural_stone_studio` 库）。

## 未做 / 边界

- 未发试用包（G5 继续暂停）。
- A 风格剩余新增分缝、荒料利用率与大小分布前后对照仍待后续任务，本批次不涉及。
- 本批次为诊断样板，production_released 保持 False；产品硬门全部实测通过。
