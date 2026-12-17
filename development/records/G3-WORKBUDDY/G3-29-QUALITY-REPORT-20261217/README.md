# G3-29 / G3-30 — Phase 3 质量报告维度补齐与禁止形态族检测门

Date: 2026-12-17
Owner: WorkBuddy / WorkBuddy Windows
Issue: #74
Branch: `workbuddy/g3-boundary-class-matrix-20261217`
Base: `e433287c1416710350cb5806a0201dce42000f61`

## 1. 范围

roadmap Phase 3 要求：

> 质量报告包括覆盖、重叠、空洞、面积守恒、边数、节点、共享边、边界、级配、尺寸和失败坐标。
>
> 禁止三角板、规则四边板、尖楔、狭长碎片、哑铃形、严重凹陷/窄颈、四岔/十字缝、长贯通缝和机械网格。

## 2. 核对发现的实际缺口

逐项核对 G1 `generation-result.schema.json` 与 `research/g2_chatgpt/` 现有实现后：

| Phase 3 要求 | 核对结果 |
|---|---|
| 覆盖 / 重叠 / 面积守恒 | 已有（`g0_bridge` 的 `coverage_delta_mm2` / `overlap_mm2`），但**未进入 G1 result** |
| 空洞（void） | **完全缺失** —— 全仓无任何 void / uncovered 检测 |
| 失败坐标 | **缺失** —— `g0_bridge.py` 的 `diagnostics.failures` 硬编码为 `[]`，冻结引擎 `violations` 携带的 `center` 坐标在转换时被丢弃 |
| 尺寸分布 | **缺失** —— 只有 `grade_summary`（面积级配），无 P/M/S 尺寸区间统计 |
| 四岔/十字缝 | 已有（冻结 `junctions.audit`） |
| 其余七类禁止形态 | **无任何显式检测门**；`split_overflow_stones` 切分超限大石存在产出狭长碎片的路径 |

## 3. 实现

### 新增

- `research/g2_chatgpt/geometry_quality_report.py` —— Phase 3 质量报告与禁止形态族检测
- `research/g2_chatgpt/test_geometry_quality_report.py` —— 21 项单元测试
- `development/records/G3-WORKBUDDY/G3-29-QUALITY-REPORT-20261217/verify_quality_report_on_real_output.py` —— 真实输出验证脚本

### 接入

- `research/g2_chatgpt/g0_bridge.py::build_g1_result` —— 计算质量报告，写入
  `diagnostics.metrics.quality_report`，并把失败项写入 `diagnostics.failures`
  （带 `code` / `severity` / `message` / `entity_ids` / `center_mm`）。

### 阈值来源（全部溯源，无新造数值）

| 判据 | 阈值 | 来源 |
|---|---|---|
| 有效边数 | 5..8 | 批准语义边政策 `precision-approved-policy.json` + 冻结 G1 契约 `genuine_effective_edge_count` |
| P/M/S 尺寸带 | S 200..500 / M 500..1200 / P 1200..1800 mm | 冻结 `natural_stone_studio.core.grading` 的 `GradingConfig.bands` |
| 最小有效宽 | 200 mm | 冻结 `GradeBand.min_effective_width_mm` |
| 最大长宽比 | 2.6 | 冻结 `GradeBand.max_aspect_ratio` |
| 四岔 / near-four-way | junctions.audit 的 SHORT 0.30 / ALIGNED 0.45 / COS 30° | 冻结 `junctions.py` |
| 面积守恒容差 | 1e-05 mm² | 已批准 `area_conservation_tolerance_mm2` |
| 三角 / 四边 | 冻结引擎的 `circular_edges`（0.15° 转角、140 mm 合并窗口、凹角为屏障） | 冻结语义边计数器 |
| 哑铃 / 窄颈 | concave 角计数使冻结计数 > 8 | 冻结计数器 + G1 契约上限 |
| 长贯通缝 | 共享缝长度 ≥ 场地对角线 | 几何事实，无新增常数 |
| 机械网格 | 主要边长重复占比 | 尺度无关判据 |

## 4. 两个关键实现决定

### 4.1 不在报告层重跑冻结语义边计数器

冻结 `ring_edges.count` 的导入会触发 `field_locked.bootstrap()`，而该引导**拒绝在同一解释器内运行两次**，会破坏冻结 G0 回归（实测 `RuntimeError: Run in a fresh interpreter`）。

**决定**：报告层不导入该计数器，而是读取**冻结引擎自己算出的** `circular_edges`。这同时保证阈值与几何永远同源于引擎，不会漂移。

### 4.2 优先使用引擎自报度量

初版报告层自行重算长宽比，得到 86.9 这类不可能值（真实石块为 1.19–2.42）。冻结引擎已按自己的定义报出 `effective_width_mm`（= 面积 / 最小旋转矩形长边）与 `aspect_ratio`。

**决定**：引擎报了度量就用引擎的，只在引擎未报时才回退到本地重算。

## 5. G1 schema 未改动

`generation-result.schema.json` 顶层是 `additionalProperties: false`，但 `diagnostics.metrics`、`$defs.issue`、`$defs.face` 均为自由对象。因此：

- 质量报告整体写入 `diagnostics.metrics.quality_report`；
- 失败项写入 `diagnostics.failures`（`issue` 类型允许额外字段）；
- **未新增任何顶层字段，未修改任何 schema 文件**。

## 6. 真实输出验证

归档真实 120m² A 风格 G0 输出经**真实 G0→G1 转换**后的质量报告：

| 维度 | 实测值 |
|---|---|
| 面数 | 761 |
| 覆盖差 | 0.0 mm² |
| 重叠 | 0.0 mm² |
| 空洞 | 0 处 |
| 失败项 | 0 |
| 边数分布 | 5:64 / 6:162 / 7:207 / 8:328 |
| 级配面积比 | M 0.6568 / S 0.3432 |
| 机械网格 | 未检出 |
| 长贯通缝 | 0 |
| 报告 digest | `ab31eca631614fcf…` |

边数分布与 G2 独立 120m² 基准（761 面、circular_edges 5:64/6:162/7:207/8:328）**逐项一致**，构成交叉验证。

证据：`development/records/G3-WORKBUDDY/G3-29-QUALITY-REPORT-20261217/evidence/`
（`quality-report-evidence.json`、`g1-result-with-quality-report.json`）。

## 6.3 检测门在真实失败样本上的交叉验证

G3-28 边界矩阵的多凹角类别在 120㎡ 尺度上**三个种子全部未过冻结硬门**（seed43 执行完成但 `local_pass=false`，seed44/45 有界失败）。冻结引擎自报 9 项违反，其中 3 块的有效边为 **3**（三角形），坐标为 (4053.7, 8253.4)、(16193.2, 8238.5)、(12145.0, 8303.8)。

用本项检测门复算该真实失败样本：

| 检测项 | 本项检测 | 冻结引擎自报 |
|---|---|---|
| `FORBIDDEN_TRIANGLE` | 3 块，中心坐标逐一对应 | 3 块（id 53 / 87 / 97） |
| `FORBIDDEN_REGULAR_QUADRILATERAL` | 1 块 | 1 块（4 边） |
| `FORBIDDEN_SHARP_WEDGE_OR_SLIVER` | 4 块 | 4 块（长宽比 3.4–3.9 超冻结上限 2.6） |
| `FORBIDDEN_NARROW_SLIVER` | 119 块 | 有效宽 136–178mm 低于冻结下限 200mm |

检测门与冻结引擎在真实失败样本上**结论一致**，构成独立交叉验证。

### 6.3.1 一次被修正的误报

初版检测门用本地重算的角计数判定哑铃/窄颈，在该样本上误报 798 块。根因：本地重算得到的是**多边形顶点数**，而冻结语义边计数器给的是**真实有效角数**（0.15° 转角 + 140mm 合并窗口，凹角视为屏障）。曲线石块的顶点数远多于其有效角数。

**修正**：哑铃/窄颈与三角/四边判据**只接受冻结引擎自报的 `circular_edges`**；没有引擎值的面标为 `frozen_corner_count_source="none"`、该族判为未验证，**不猜一个数**。修正后误报归零，三角形检测数从 2 回到与引擎一致的 3。

## 7. 自检

- `python -m unittest discover -s research/g2_chatgpt`：283 项 OK（skipped=17）
- `python -m unittest discover -s research/g2_chatgpt -p test_geometry_quality_report.py`：22/22 OK
- 冻结 `field_locked.bootstrap` 契约未被破坏（`test_precision_policy` 与 `test_g2_integrated_regression` 恢复通过）
- `tools/validate_g1_schemas.py` / `tools/verify_governance.py` / `tests/governance` 30/30 全部 PASS

## 8. 边界

- 本项只做**测量与检测**，不改几何、不改算法路线、不放宽任何阈值。
- 未改冻结 G0/G1/APP、ABCDE 原图、G1 schema、容差政策、质量门槛、已验收布局。
- 阈值全部溯源到既有冻结来源；无来源的维度标为未验证而非给一个编造的数。
- 禁止形态族的**视觉**判定（卵石化、机械感、凸凹互补）属 G4 用户视觉验收，不在本项范围。
- G3 整门仍 NOT VERIFIED。
