# G3-28 — roadmap Phase 3 边界类别矩阵回归（120㎡正式样板 + 多随机种子）

Date: 2026-12-17
Owner: WorkBuddy / WorkBuddy Windows
Issue: #74
Branch: `workbuddy/g3-boundary-class-matrix-20261217`
Base: `e433287c1416710350cb5806a0201dce42000f61`

## 1. Scope

roadmap Phase 3 明确要求：

> 120㎡作为正式几何样板；矩形、曲线、L/U、狭长、多凹角、树池孔洞、多区域均纳入回归，多随机种子验证稳定性。

本 Issue 交付 roadmap 点名的**边界类别矩阵回归能力**及其真实执行证据。

### 与 G2 的边界（不重复已验证内容）

G2 已实测并**不重测**：

- arc / spline / bulge / hole 四类固定夹具 @1170×570，单种子（G2-12）
- 多铺装区域（G2-26）
- 同一原始 CAD 多外轮廓（G2-27）

G2 **从未执行过**、因此属于 G3 新增范围：

- L 形、U 形、狭长、多凹角 四类边界
- 120㎡ 尺度下的多随机种子稳定性

任意轮廓能力本身在 G2 已验证，本项不重新论证。

## 2. Implementation

### 新增能力

| File | Role |
|---|---|
| `research/g2_chatgpt/boundary_class_matrix.py` | 8 类边界的确定性 DXF 构造、冻结引擎调度、结构化矩阵摘要与 CSV |
| `research/g2_chatgpt/_boundary_class_runner.py` | 每类每种子的独立新解释器执行器 |
| `research/g2_chatgpt/test_boundary_class_matrix.py` | 12 项单元测试 |

### 冻结资产零改动

冻结引擎 `development/records/G0-LIVE-REGION/regions.py` 是**域感知**引擎：
`load_boundary` → `domain` → `partition(domain, ...)` → `optimize(..., domain)` →
`allocate` → `deliver`。域直接取自 CAD 轮廓本身，不是矩形假设。

其 `generate()` 入口内写死了 38s（partition）/ 80s（allocate）两个**小样执行超时**。
为在 120㎡ 尺度上运行，本 runner 调用**同一批冻结函数**并传入显式预算
（`deadline = start + budget`），**未编辑任何冻结文件**：

```
regions.partition(domain, count, seed, profile, deadline)
regions.optimize(pts, adj, w, h, count, unit, areas/unit**2, regions.ALIGNED, net, domain)
regions.allocate(pts, adj, style, seed, profile, unit, net, deadline)
regions.deliver(out, data, start)
```

未改动项：风格档（`profiles.json` + 原图 SHA）、几何路径、容差政策、质量门槛、
G1 契约、ABCDE 原图、已验收布局。

### 硬门（全部来自冻结引擎自身，未放宽）

`regions.check()` 原生判定并由本项原样采集：

- 节点审计 `ok`（四岔 / near-four-way）
- 壁面漂移 `wall_drift_mm`
- 面积守恒 `area_error_mm2`
- 重叠 `overlap_mm2`
- 每块违反项（有效边 <5、净料不匹配、硬失败）
- CAD 回读 `cad_faces` / `cad_delta_mm2` / 碎片数

### 执行规则

- 每类每种子**一次**真实执行，无 seed scan、无重试、无恢复种子。
- 不择优选取：矩阵如实保留通过与失败，失败类别保留有界失败证据与失败坐标。
- `production_released=false`、`visual_accepted=false`、`diagnostic_only=true` 由冻结引擎写入。
- 每类每种子独立解释器（冻结 `five.py` 的 bootstrap 不能在同一进程重复导入）。

## 3. Boundary classes

每类在 16766 × 7153.7 mm 框内构造，**净铺装面积统一归一到 120.000 m²**，石块数按冻结 A 风格密度
推导为 **800**（120e6 / (3000×1900) × 38 ≈ 800），保证各类别石块尺度可比。

| Class | 边界特征 | 场地尺寸 (mm) | 长宽比 |
|---|---|---|---|
| `rectangle` | 闭合外环，对照组 | 16768 × 7157 | 2.3 |
| `curve` | 真实曲线顶边（48 段采样，51 顶点） | 19143 × 7516 | 2.5 |
| `l_shape` | L 形，单凹角 | 20559 × 8775 | 2.3 |
| `u_shape` | U 形，顶部中央缺口 | 18766 × 8009 | 2.3 |
| `narrow` | 狭长带（常规场地，4:1） | 21909 × 5477 | 4.0 |
| `multi_concave` | 顶边 4 处连续凹角（16 顶点） | 20232 × 8635 | 2.3 |
| `tree_hole` | 外环 + 内部圆孔（树池） | 16905 × 7215 | 2.3 |
| `multi_region` | 两个不相连外环 | 8430 × 7821 | 1.1 |
| `narrow_extreme` | 狭长带（极端条件，见下） | 105251 × 1140 | 92.3 |

夹具字节可重复且各类互不相同（有单元测试保证）。

### 狭长类的双口径

120 m² 的固定面积与 1170×570 mm 的冻结净料共同决定了"狭长"的可行区间：

- `narrow`（4:1）：常规狭长场地，净料可横置，**预期可执行**。
- `narrow_extreme`（92:1）：带宽 = 2×净料短边 = 1140 mm。等面积下必然得到约 92:1 的极端长宽比，
  此时冻结引擎的 `field_limits.stone` 无法把石块边集干净地 polygonize 成单一多边形
  （`Open or intersecting stone`），**预期为有界失败**。

两个口径都真实执行并如实报告：失败条件保留完整证据与失败原因，不伪造通过，也不因失败而删除该条件。

## 3.1 冻结引擎的适用边界（开发中定位）

冻结引擎有两条域感知路径，适用边界不同：

| Path | 边界假设 | 适用 |
|---|---|---|
| `regions.generate` | `closed_walls` 要求边界环**每个顶点**都是墙体接点 | 仅顶点很少的简单环（矩形 4 点、L 形 6 点） |
| `curve_trial.generate` | 边界接点绑定到源曲线参数域，不要求环顶点是接点 | 曲线、密集采样环、孔洞、多区域（G2-12 四夹具所用路径） |

本矩阵的 runner 采用 `curve_trial` 路径。该路径同时给出原生 CAD 不变性证明
（`native_unchanged=true`）、接点漂移上限（`max_contact_mm`）与弦误差上限（`chord_limit_mm`）。

## 4. Results

24 组（8 类 × 3 种子）真实冻结 G0 执行，120㎡ / 800 块 / A 风格，耗时 2.76 小时。
结构化结果见 `matrix/matrix-summary.json` 与 `matrix/matrix-summary.csv`。

### 4.1 逐类结果

| Class | seed43 | seed44 | seed45 | 说明 |
|---|---|---|---|---|
| `rectangle` | PASS | PASS | PASS | 对照组 |
| `curve` | PASS | PASS | PASS | 51 顶点曲线边界 |
| `l_shape` | PASS | PASS | PASS | 6 顶点 L 形 |
| `u_shape` | PASS | PASS | PASS | 8 顶点 U 形 |
| `narrow` | PASS | PASS | PASS | 4:1 狭长带 |
| `multi_concave` | **FAIL** | **ERR** | **FAIL** | 形态违反（9 / — / 8 项） |
| `tree_hole` | **FAIL** | PASS | **FAIL** | near-four-way 1 处 |
| `narrow_extreme` | **ERR** | **ERR** | **ERR** | 石块无法闭合 |

**16 组通过 / 8 组未过。**

### 4.2 通过组的共同特征

全部 15 个 PASS 组（矩形 3 + 曲线 3 + L 3 + U 3 + 狭长 3）：

- 四岔交汇 `four = 0`
- near-four-way `near = 0`
- 形态违反 `violations = 0`
- 面积守恒误差 `area_error_mm2 = 0.0`
- CAD 回读 `cad_faces = 800`，`cad_delta_mm2 = 0.0`
- 冻结引擎自身 `local_pass = true`

即：**冻结 G0 在矩形、曲线、L 形、U 形、常规狭长五类边界上，于 120㎡ 尺度、800 块、
三随机种子下全部通过全部几何硬门**，且多随机种子结果稳定（无种子相关的通过/失败摆动）。

### 4.3 失败组的性质

失败组的几何本身正确（`area_error_mm2 = 0.0`，无四岔、无交叉），问题在**形态**：

| Class | 种子 | 失败性质 | 冻结引擎报告 |
|---|---|---|---|
| `multi_concave` | 43 | 形态违反 9 项 | 3 块有效边 **3**（三角板）、1 块 4 边、4 块长宽比 3.4–3.9（超冻结上限 2.6）、其余有效宽 136–178mm（低于冻结下限 200mm） |
| `multi_concave` | 44 | 有界失败 | `ValueError` |
| `multi_concave` | 45 | 形态违反 8 项 | 同类 |
| `tree_hole` | 43 / 45 | near-four-way 1 处 | 孔缘交汇点 |
| `narrow_extreme` | 43/44/45 | 有界失败 | `field_limits.stone`：`Open or intersecting stone` |

根因是**凹角与孔缘处产生的边界石块形态**：狭小空间导致三角形、狭长碎片与近四岔交汇。
这正是 roadmap Phase 3 禁止的形态类别。G3-29/G3-30 新增的检测门在该真实失败样本上与冻结引擎
结论**逐一对应**（3 块三角形中心坐标完全一致），构成独立交叉验证。

### 4.4 已排除的类别

`multi_region`（一个 DXF 内两个不相连外环）在生成前即被拒：冻结 `native.outline` 只接受
**单一连通区域**。多区域与多外轮廓组合能力已由 G2-26（独立铺装区域）与 G2-27（同源精确分区）
覆盖并已合并，不属于边界**形态**类别，故从矩阵移除；该轮 3 组有界失败保留于
`matrix/cases/multi_region/` 作为证据，并在 `matrix-summary.json` 的 `excluded_classes` 中说明。

### 4.5 结论

冻结 G0 引擎的 120㎡ 边界类别覆盖是**部分**的：

- **通过**：矩形、曲线、L 形、U 形、狭长（4:1）——五类，三种子全通过且稳定；
- **未通过**：多凹角、树池孔洞、极端长宽比——三类。

按 `architecture/G1/G3-WORKBUDDY-HANDOFF.md`，凹角/孔缘的边界石块形态属核心几何与视觉路线，
由 G3 核心负责人裁定，不在报告层或阈值层绕过。本项提供的是**可复现的失败证据与最小反例**。

## 5. Boundaries

- 仅 G3-28 一个有界任务完成。**G3 整门仍 NOT VERIFIED。**
- 不声称 G4 逐图视觉验收、G5 施工/加工实物验收、G6 发布验收。
- 不改冻结 G0/G1/APP、ABCDE 原图、容差政策、质量门槛或已验收布局。
- 本项为同端自审，不冒充独立复核；核心视觉/算法裁定仍属 G3 核心负责人。
