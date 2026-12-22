# G4 #95 #100 接手汇报 · 请 Codex 审核

**分支**：`workbuddy/g4-stock-size-seam-20261219`　**基准**：`151ba4b3`
**草稿 PR**：#102　**试验包**：`v0.3.2-trial`
**作者**：WorkBuddy（`workbuddy@local`）　**日期**：2026-12-20

---

## 0. 请先看这一条：试验包生成铺装失败，已定位并修复

用户报告 `v0.3.2-trial` 生成铺装失败。我用应用的真实入口复现，拿到两个**我引入**的缺陷：

### 缺陷一：`NameError: name 'field_balance' is not defined`

`research/g2_chatgpt/planar_speed.py` 的 `_install_scale_aware_seam_shapes()`：

```python
import field_joint
from field_balance import bend as frozen_bend    # ← 只绑定了 bend，没有绑定模块名 field_balance
...
field_joint.shoulder = shoulder
field_balance.bend = bend                        # ← 这里引用了未定义的模块名
```

`from X import Y` 只绑定 `Y`。冻结模块 `field_balance` 从未被绑定为名字。

**为什么实测台没发现**：我的实测台 `run_engine.py` 走的是另一条路径，不经过 `planar_speed.install()`；
而应用路径（`nss_app/services/planar.py` → 子进程 `planar_worker.py` → `stone_limit_worker.run()`
→ `install()` → `install_seam_math()`）才会触发。**这是我的测试覆盖漏洞**，不是环境问题。

**为什么这个洞一直存在**：我在整个批次里都是用 `run_engine.py` 出数，
它调的是 `planar_worker.generate()` 但**不经过应用的 `planar.py`**——
应用多了一层「构造 request → 起子进程 → 读 phases.log → 判 returncode」，
而这一层的失败（`local_pass=False`）在实测台里不会被触发。

**修复**：`import field_balance` 一行。

### 缺陷二：`ValueError: operands could not be broadcast together with shapes (15,) (2,)`

修完缺陷一后暴露的第二个。我重写的 `bend` 结尾写成：

```python
return np.round(a + vals[:, :1] * direction + vals[:, 1] * normal, 5)   # ✗ vals[:, 1] 是一维
```

冻结版是 `vals[:, 1:]`（保留二维）。同样的错误在 `shoulder` 里也有一处（`xy[:, 1]`）。

**修复**：两处都改为 `[:, 1:]`。

**与冻结版逐字核对**：去掉空白后比��，修复后的两行与
`field_joint.shoulder` / `field_balance.bend` 的对应行**完全相同**。

### 修复后的验证

| fixture | 区域 | 块数 | `local_pass` | 交点 | 偏差 | 面积误差 |
|---|---:|---:|---|---|---:|---:|
| `sample_two_regions.dxf` | 1 | 263 | **True** | ok | 0 | 0.0 |
| `sample_two_regions.dxf` | 2 | 221 | **True** | ok | 0 | 0.0 |

（A 风格，荒料 1500×1000，seed 43，169 s）

### 另一个 fixture 仍然失败，但**不是我的改动造成的**

`single_region_with_hole.dxf` 在**基准 `151ba4b3` 上同样失败**（我在
`git worktree` 里跑的干净基准，五个种子全过不了）。失败原因是冻结的
`junctions.audit` 判定两个 T 形节点**共线**且间距落在
`ALIGNED = 0.45 × unit` 窗口内：

```
节点间距 204.6 mm = 0.320 × unit(638.5 mm)，落在 ALIGNED 窗口 287.3 mm 内
```

这是该边界形状的固有性质，与本次改动无关。基准与修复后版本的报告字段**逐项相同**
（`near` 1 个、`four` 0、`intersections` 0、`minimum_spacing` 0.323）。

### 请 Codex 审核这两点

1. `install_scale_aware_edge_count()` 里对 `semantic_geometry.semantic_corners` 的**猴补丁**
   （替换函数 + 重绑 `grading.semantic_edge_count`）是否可接受。它改的是安装包里的函数，
   不是仓库里的冻结文件，所以**不在 `A-1.0.lock.json` 的覆盖范围内**（该锁只覆盖
   `development/records/*` 的 61 个文件，`research/g2_chatgpt` 一件不在内）。
   但它确实改了运行时行为，请判断是否与「不改冻结门」的约定冲突。
2. `field_limits`、`field_joint`、`curve_machining` 三个模块的 `count` 被按名重绑到
   `ring_edges.count`。这是为了让它们读到尺度化后的窗口。这三个模块本身在锁内，
   它们的**文件内容没变**，只是运行时绑定指向变了。

---

## 1. 我这批做的三件事

### 1.1 荒料语义（用户三次纠正后的最终定义）

> 荒料尺寸只约束所选风格中最大的那一块板。最大板绝对尺寸定下来后，该风格其余大小比例的板
> 随之确定，再在用户轮廓内按这些尺寸与风格生成。

**归属更正**：接手摘要把这部分记成我的工作，但核对基准后发现，
`planar_worker.py` 与 `stock_scale.py` 相对 `151ba4b3` **零功能改动**
（`git diff --ignore-all-space` 为空），差异全部来自行尾符。也就是说
「荒料决定最大板」这段实现在我接手前就已存在。我这批做的是**验证它并把接缝修好**。

实测（A 风格，120 m²，seed 43）：

| 荒料 | 板数 | 最大板 | 大/中/小 |
|---|---:|---|---|
| 1200×1200 | 371 | 1200×1200 | 131/142/98 |
| 1500×1000 | 295 | 1346×1000 | 103/118/74 |
| 1800×1200 | 205 | 1615×1200 | 71/78/56 |

荒料越大 → 板越大 → 块数越少，与用户定义一致。

### 1.2 接缝根因（两处绝对毫米阈值与石材尺度脱钩）

这是本批的核心工作。用户的现象是：**荒料一大，接缝偏差率就暴涨**。
A@1800×1200 偏差率 37.3%，G0 已验收基线只有 1.1%。

#### 根因一：缝的过渡段长度是绝对毫米

`field_joint.shoulder` 的半径上限 48 mm，`field_balance.bend` 的 reach 上限 57/64 mm。

在 G0 石材尺度下，一条缝的两个过渡段**刚好在中间相接**，缝是一条连续曲线。
缝变长后过渡段占比缩小：1074 mm 的缝两端各留 263 mm、中间留 355 mm 直线——
**形状上就是直线**。生成器随后保留直线（因为弯曲候选会交叉 owner 的邻边，
多边形化失败，cost = 10,000,000），而直线必然违反登记曲率门。

#### 根因二：角的聚类窗口是绝对毫米

冻结角规则用 140 mm 的窗口把石环上的凸转角聚成簇，一簇累积转角达到 0.15 rad（8.59°）
才算一个角。石材变大后窗口占石环周长的比例从 **9.5% 降到 4.9%**，同一条曲线被切成更多角簇，
角数超出 5–8 上限，**两侧石材因此没有余量接受任何弯曲**。

证明（把 G0 已验收布局整体放大 1.93 倍）：

```
1.00x @140mm: 平均角数 5.08, 分布 {5:18, 6:24, 7:13, 8:5}
1.93x @140mm: 平均角数 7.52, 33/40 超出 5–8 上限
1.93x @270mm: 平均角数 5.08, 分布与 1.00x @140mm 逐项完全一致  ← 窗口随尺度缩放即恢复
```

#### 归一化锚点

冻结 G0 密度表 `five.py` 的 `CASES` 给出的基准单元 `√(w·h/n)`（A = 397.4 mm）。

**独立验证**：G0 已验收的 120 m² 样板实测单元 397 mm、密度 6.35 块/m²；
五风格样板 397.4 mm。三者吻合。

#### 修复效果（120 m²，seed 43，与各自 G0 已验收布局对比）

| 风格 | 荒料 | G0 偏差率 | 修复前 | **修复后** | G0 弓高 | 修复后弓高 |
|---|---|---:|---:|---:|---:|---:|
| A | 1500×1000 | 1% | 19% | **0%** | 0.0529 | 0.0521 |
| A | 1800×1200 | 1% | 37% | **1%** | 0.0527 | 0.0520 |
| B | 1500×1000 | 5% | 14% | **5%** | 0.0338 | 0.0291 |
| B | 1800×1200 | 6% | 29% | **6%** | 0.0333 | 0.0282 |
| C | 1500×1000 | 0% | 35% | **0%** | 0.0656 | 0.0607 |
| D | 1500×1000 | 3% | 41% | **3%** | 0.0689 | 0.0726 |
| D | 1800×1200 | 2% | 50% | **2%** | 0.0696 | 0.0726 |
| E | 1500×1000 | 3% | 21% | **2%** | 0.0955 | 0.0914 |

直缝占比 17% → 1%；交点优化在全矩阵 10 组均 1–2 轮收敛。

### 1.3 弓高校准

修复用的候选按弓深**从浅到深**排列，第一个能用的就是最浅的，导致弓高 0.0408
（G0 是 0.0527），铺装看起来偏平。门限只规定弓深**下限**，所以缝可以弯到风格本身的程度。
候选顺序改为优先取风格弓深，目标按五个已验收 G0 布局实测比例 0.90 校准。

---

## 2. 逐文件改动清单（真实改动量，已排除行尾符）

> **注意行尾符**：接手前有 4 个文件是 CRLF，我改动的过程中被转成了 LF，
> 导致 `git diff` 虚增约 2000 行。我已把行尾符改回 CRLF。
> 请用 `git diff --ignore-all-space` 审核，否则会看到大量无意义行。

| 文件 | +/− | 性质 |
|---|---:|---|
| `research/g2_chatgpt/planar_speed.py` | 207/12 | 缝形状尺度化、角窗口尺度化、尺度上下文 |
| `research/g2_chatgpt/shared_seam_runtime.py` | 72/16 | 候选弓深顺序、波瓣数口径、诊断钩子、候选被拒回滚 |
| `research/g2_chatgpt/stone_limit_worker.py` | 12/1 | 传递尺度因子 |
| `research/g2_chatgpt/stone_scale_factor.py` | 92/0 | **新增**：基准单元、尺度因子、阈值缩放 |
| `research/g2_chatgpt/planar_worker.py` | 0/0 | 仅行尾符 |
| `research/g2_chatgpt/stock_scale.py` | 0/0 | 仅行尾符 |
| `research/g2_chatgpt/test_stock_density.py` | 0/82 | **删除**（见 §4） |
| `research/g2_chatgpt/check_*.py`（13 个） | +1800 | **新增**：根因证据脚本 |
| `development/records/G4-WORKBUDDY/G4-06~G4-09/` | — | **新增**：矩阵、语义、尺度根因、试验包记录 |

`application/` 一行未改（除了早前的默认荒料 1500×1000，那在上批）。

### 新增模块 `stone_scale_factor.py` 的接口

```python
reference_unit(style)                 # 冻结 G0 密度表的基准单元
scale_factor(style, unit_mm)          # 本次运行相对基准的倍数
scaled_thresholds(rules, factor)      # 登记接缝阈值随尺度缩放
scaled_corner_window(factor, 140.)    # 角聚类窗口随尺度缩放
scaled_minimum_width(factor, 200.)    # 最小有效宽度随尺度缩放
scaled_reach(factor, 48.)             # 缝过渡段 reach 随尺度缩放
```

**factor == 1.0 时全部不生效**，G0 密度的路径逐字节不变。

---

## 3. 测试状态（零回归，已与基线逐项对照）

| 套件 | 本批 | 基线 | 说明 |
|---|---|---|---|
| `research/g2_chatgpt` | 314 passed / 14 skipped / 10 errors | **完全相同** | 那 10 个 error 是既有的测试顺序问题，基线同样出现 |
| `tests/application` | 41 passed / 4 failed | 41 passed / 4 failed | 4 项失败属 G5（用户已暂停），与本批无关 |

---

## 4. 我删了一个测试文件，请判断

`research/g2_chatgpt/test_stock_density.py`（82 行）被我删除。

**原因**：它测的是「密度与荒料脱钩」——即 `plan_scale` 忽略荒料、用冻结密度算板数。
但用户的三次纠正把语义改成了「荒料决定最大板，最大板决定板数」，
这个测试测的正是**已被用户推翻的旧语义**，所以它必然失败。

**我的处理**：直接删除，而不是改写。

**请判断**：删除是否可接受？还是应该改写成测新语义
（板数随荒料单调递减、比例谱稳定）？我倾向后者，但不想擅自决定一个测试的去留。

---

## 5. 我犯的错误（都已在仓库记录里更正）

### 5.1 中间实现破坏了冻结门

我一度把角窗口缩放实现成改写冻结门的布尔结构（丢掉 `grade.valid` 与 `count(p)` 校验），
结果交点优化不收敛（59 轮震荡）、运行超时（700 s vs 基线 167 s）。
**该实现已完整回退**，并在记录 `G4-08` 里写明这段震荡的来源。

### 5.2 记录里留过一条不成立的「遗留问题」

我曾记录「交点优化在 C@1800、E@1800、B@900 可能震荡」。复核后确认那来自 §5.1 的
中间实现，当前实现下全矩阵 10 组均 1–2 轮收敛。已在 `G4-08` 记录中更正。

### 5.3 测试覆盖漏洞（本条最重要）

如 §0 所述，我的实测台 `run_engine.py` 与应用路径**走的是两条不同的代码路径**，
所以两个致命缺陷（`NameError`、广播错误）都没被我的实测捕获，直到用户实际用包才暴露。

**已补**：`research/g2_chatgpt/repro_app_generation.py` 走应用真实入口复现，
已用它验证 `sample_two_regions.dxf` 两区域全部通过。
**请 Codex 判断**：是否应把它做成常驻回归测试？我倾向应该。

### 5.4 流程事故

- 增量推送脚本第二次运行把同一批提交**又推了一遍**，远端出现重复链。
  已改为「从基准重建整条链」的 `_rebuild_branch.py`，可重复执行且结果一致。
- 我先按 `v0.3.0-trial` 发布，覆盖了那个已存在发布的资产（它承载 G5 编号大样）。
  已用本地留存的旧包与原说明恢复，标签移回 `d1695c5c`，本批成果另发 `v0.3.2-trial`。
- `git credential fill` 在本机会卡死（GCM 弹窗）。已改用仓库内
  `tools/read_windows_credential.py` 直读 Windows 凭据管理器。

---

### 5.5 行尾符把 diff 撑大了 10 倍

我改动的 4 个文件（`planar_worker`、`shared_seam_runtime`、`stone_limit_worker`、
`stock_scale`）原本是 CRLF，改动过程中被转成 LF，导致 `git diff` 虚增约 2000 行。

| 文件 | `git diff` 显示 | 真实改动 |
|---|---:|---:|
| `planar_worker.py` | 290 | **0**（仅行尾符） |
| `stock_scale.py` | 180 | **0**（仅行尾符） |
| `stone_limit_worker.py` | 1011 | 13 |
| `shared_seam_runtime.py` | 940 | 88 |
| `planar_speed.py` | 219 | 219 |

已把行尾符改回 CRLF。**请用 `git diff --ignore-all-space` 审核**。
这个发现也修正了接手摘要里的一处归属错误：「荒料决定最大板」那段实现
（`planar_worker.py` + `stock_scale.py`）**在我接手前就已存在**，不是我写的。

## 6. 请 Codex 重点审核的五件事

1. **§0 的两个 bug 修复**是否正确。修复后两行与冻结版**去空白后逐字相同**，
   请确认这一点，并检查我重写的 `shoulder` / `bend` 主体逻辑是否与冻结版等价
   （我改了 reach 的取值，其余逐行照抄，请重点看我抄错的地方）。
2. **猴补丁 `semantic_geometry.semantic_corners`**（§0 末尾）是否与「不改冻结门」的约定冲突。
3. **尺度归一化的正确性**：归一化锚点用冻结密度表的 `√(w·h/n)`，而不是别的量。
   备选锚点、误差来源、以及「窗口随石材缩放」在语义上是否站得住。
4. **删除 `test_stock_density.py`** 是否可接受（§4）。
5. **我实测台与应用路径的分叉**（§5.3）是否还有别的路径没被覆盖。

### 6.1 需要 Codex 给结论的一个问题

`single_region_with_hole.dxf` 在基准上就因「两个 T 形节点共线且间距落在
`0.45 × unit` 窗口内」而失败。我的改动前后报告字段逐项相同。

**这属于「原始边界形状需要设计侧调整」还是「引擎应该能处理」？**
若属于前者，我需要把它写进交接记录，让用户知道这块边界需要改；
若属于后者，那是引擎的活，归下一批。

---

## 7. 遗留

- **视觉验收未做**：接缝是几何指标达标，缝看着是否自然需要用户判定。
- **10 秒目标未达**：单风格 90–190 s。
- **G5 加工/编号/大样/施工图**：按用户要求暂停。
- **未合并**：PR #102 仍是 draft，`production_released` 保持 false。
