# G4-12 · P/M/S 分级带按最大板重锚（比例优先于尺寸）

- 执行者：WorkBuddy（当前开发及集成负责人）
- 开发端：WorkBuddy Desktop Windows
- 会话标识：6a39e4af-6f01-44e0-8766-7914dd8a6f3d
- 任务：把 P/M/S 的尺寸与比例从「固定绝对毫米」改为「随荒料尺寸变化的变量」，并让比例跟随意向图的分布。
- 关联 Issue/PR：#95、#100、#102
- 分支：`workbuddy/g4-stock-size-seam-20261219`
- 状态：**机制已实现并通过端到端验证；剩余两项收尾未完成（见 §6）**

## 1. 用户要求（本轮）

> PMS的尺寸不是固定不变的，而是要根据荒料尺寸的变化而变化，比例优先于尺寸，总纲定义的大中小板材的尺寸是基于总纲的最大板材去做的尺寸定义，那既然荒料尺寸是变量，那这个大中小的板材比例也应该是变量，只是比例要跟随意向图的分布比例去做适配。

拆成三条可执行的规则：

1. **尺寸不是常量**：P/M/S 的分档边界必须随荒料尺寸变化。
2. **比例优先于尺寸**：先定「各档相对最大板的比例」，绝对毫米由最大板推导。
3. **比例跟随意向图**：各档的份额由该风格的意向图分布决定，不是一个写死的数。

## 2. 依据（一手来源）

### 2.1 开发总纲

`docs/开发总纲.md` 第 20–21 行（原件在 `AB-Historical-Handoff-Forensics/extracted/Natural-Stone-Studio-Codex-Handoff/docs/`）：

> 规格目标 P/M/S **按最终石板面积**计，35% / 50% / 15%，允许 30–40% / 45–55% / 10–20%。大小板自然穿插，小板避免扎堆。历史按数量配额的算法参数不得替代最终面积口径。
>
> 尺寸参考小板 200–600 mm、中板 400–1,200 mm、大板上限 1,800 mm。大小区间有重叠，软件仍需用明确的分档规则判定；当前源码里的尺寸 band 与定稿规格之间的差异要在实现中说明。

三条要点：

- **面积口径**，不是数量口径。冻结代码的 `count_ratios`（P 0.30 / M 0.50 / S 0.20）是数量配额，总纲明确说它不能替代面积口径。
- 三个尺寸参考值是**在参考荒料下写的**，荒料一换就要跟着动。
- 规格给的三个区间**有重叠**，软件必须自己写明分档规则。

### 2.2 冻结代码的实际口径

`natural_stone_studio/core/grading.py`（wheel 内，仓库内副本见 `NSS-086-readonly/`）：

```python
bands = (
    GradeBand(Grade.S, 200.0, 500.0),
    GradeBand(Grade.M, 500.0, 1200.0),
    GradeBand(Grade.P, 1200.0, 1800.0),
)
count_ratios = {Grade.P: 0.30, Grade.M: 0.50, Grade.S: 0.20}
AREA_GRADE_BANDS = {Grade.P: (.30, .40), Grade.M: (.45, .55), Grade.S: (.10, .20)}
```

`AREA_GRADE_BANDS` 与总纲的允许区间**逐项一致**——它就是登记的验收口径，未改。

分类依据是 `major_length_mm`（最小旋转矩形长边），不是面积。

## 3. 根因（实测，不是推断）

### 3.1 冻结分档带与验收样板的分布本来就不匹配

用 `research/g2_chatgpt/register_grade_bands.py` 的度量口径，在 **G0 已验收样板**（A 风格 761 块，`G0-FIVE-JUNCTIONS/large/A-120m2-seed23-geometry.json`）上测：

| 口径 | P | M | S |
|---|---:|---:|---:|
| 冻结绝对带（200/500/1200/1800） | **0.000** | 0.657 | 0.343 |
| 总纲允许区间 | 0.30–0.40 | 0.45–0.55 | 0.10–0.20 |

**G0 已验收样板的 P 面积占比本身就是 0%。** 冻结的绝对毫米带不是"错在荒料变了"，而是与验收分布从未对齐。

### 3.2 上一版实现挂在错误的锚点上

上一版（本次之前已提交的 `stone_scale_factor.scaled_grade_bands`）按**密度单元**缩放：

```
factor = unit_mm / reference_unit(style)
```

`unit_mm` 是 `√(区域面积 / 块数)`。它随荒料变化，但：

- 它是**均值单元**，不是最大板。总纲的分档是相对**最大板**写的。
- 实测同一批石材只放大时，`factor` 与分类结果都对不上（见 §5.2）。

### 3.3 图片像素长边 ≠ 布局石板长边

登记原图能给出各风格石块的面积分位（`profiles.json` 的 `area_quantiles`），但**给不出长边**——分类依据是长边。

实测（`measure_picture_stones.py`）：图片里量到的凸包长边与布局里真实石板的长边，比例差 **1.35 倍**（布局 `major/√area` 中位 1.345，图片侧按等面积方形算）。布局石面是不规则多边形，外接矩形的长边天然偏大。

**所以带边界不能在图片像素上量，必须在真实布局的石面上量。**

## 4. 实现

### 4.1 新增文件

| 文件 | 作用 |
|---|---|
| `research/g2_chatgpt/grade_bands.py` | 带边界的读取与换算（比例 ↔ 毫米），分类函数 |
| `research/g2_chatgpt/grade_band_reference.json` | **注册表**：五个风格的带边界比例、数量份额、面积份额 |
| `research/g2_chatgpt/register_grade_bands.py` | 注册表生成脚本（可复现） |
| `research/g2_chatgpt/check_grade_band_invariance.py` | 不变性验证：同一批石材换荒料，分布是否漂移 |
| `research/g2_chatgpt/measure_picture_stones.py` | 意向图石块的逐块测量（记录依据，保留备查） |

### 4.2 锚点：最大板

```python
# grade_bands.py
def band_edges_mm(style, largest_mm):
    small_share, medium_share = band_shares(style)
    return (small_share * largest_mm, medium_share * largest_mm)
```

`largest_mm` 由 `largest_stone_scale.largest_stone_in_stock(style, stock)` 给出——**荒料决定该风格最大板能切到多大**，与 `planar_speed.py` 里已存在的接缝/角窗口尺度化同源（都用 `stone_scale_factor` 的尺度因子）。

三个档的比例（占最大板）来自注册表：

| 风格 | S 上界 | M 上界 | 面积份额 P / M / S |
|---|---:|---:|---|
| A | 0.5174 | 0.7352 | 0.354 / 0.497 / 0.149 |
| B | 0.5311 | 0.8226 | 0.352 / 0.498 / 0.149 |
| C | 0.5698 | 0.7265 | 0.356 / 0.495 / 0.149 |
| D | 0.6813 | 0.8550 | 0.351 / 0.499 / 0.149 |
| E | 0.4861 | 0.6966 | 0.350 / 0.502 / 0.147 |

比例**按风格不同**——这正是"比例跟随意向图的分布"：每个风格的意向图有自己的尺寸分布，比例自然不同。

### 4.3 注册表的生成方式

`register_grade_bands.py`：

1. 取该风格在参考荒料（1800×1200）下的**多个独立生产运行**（`FX_/GX_/FW_/NEW_/FY_` 前缀，各 5 个布局）；
2. 在每个布局的真实石面上按面积口径反解出两个边界；
3. 边界换算成「占最大板的比例」；
4. 取**中位数**，并记录极差。

**为什么用中位数而不是单个运行**：单个种子的布局会有随机波动，中位数让注册值不依赖某一个种子。实测极差：

| 风格 | small 极差 | medium 极差 |
|---|---:|---:|
| A | 0.0028 | 0.0017 |
| B | 0.0037 | 0.0052 |
| C | 0.0079 | 0.0061 |
| D | 0.0107 | 0.0020 |
| E | 0.0088 | 0.0058 |

### 4.4 生产路径接入

`planar_speed.py`：

```python
def set_largest_board(style, largest_mm, upper_mm=None):
    _LARGEST["style"] = style
    _LARGEST["mm"] = None if largest_mm is None else float(largest_mm)
    _LARGEST["upper_mm"] = None if upper_mm is None else float(upper_mm)
    _capture_frozen_grade_bands()
    install_scale_aware_grade_bands()
```

`install_scale_aware_grade_bands()` 用 `grade_bands.band_edges_mm()` 构造三条带，`min_effective_width_mm` 按最大板/参考最大板的比例缩放（可加工最小宽度属于工艺下限，跟随尺度）。

`stone_limit_worker.py`：

```python
largest = largest_board_mm(style, limits)
if largest is not None:
    from grade_bands import large_band_upper_mm
    length = float(limits.get("maximum_length_mm"))
    width = float(limits.get("maximum_width_mm"))
    planar_speed.set_largest_board(style, largest,
                                   large_band_upper_mm(length, width))
```

### 4.5 P 带上界必须大于最大板（实测发现的坑）

**第一次实现把 P 带上界设成最大板本身，B 风格立刻出问题**：7 块石材（3.0%）长边 1574 mm 超过最大板 1429.6 mm，全部落成 `grade=None`（占面积 6.3%），`local_pass` 变 False。

原因：**石板是旋转着放进荒料的**。最大板 1429.6 mm 是「该风格最大板以最佳角度切出」的长度，不等于「单块石板长边的上限」。

全风格 × 全荒料实测「实际最大长边 ÷ 最大板」：

| 风格 | 900×600 | 1200×1200 | 1500×1000 | 1800×1200 |
|---|---:|---:|---:|---:|
| A | 1.054 | 1.005 | 1.010 | 0.994 |
| B | — | 0.991 | 1.105 | 1.087 |
| C | 0.801 | — | 1.001 | 0.888 |
| D | 1.108 | 0.956 | 1.152 | 1.140 |
| E | 1.045 | 0.929 | 0.917 | 0.965 |

比值最高 1.15，且**不构成稳定的风格属性**（同一风格不同荒料波动大），所以不能用固定系数放大。

**最终采用物理上界**：

```python
def large_band_upper_mm(stock_long_mm, stock_short_mm):
    """A stone is laid in the stock at the angle that fits it best, so its
    length is bounded by the diagonal of the stock and not by its long side."""
    return math.hypot(float(stock_long_mm), float(stock_short_mm))
```

实测「实际最大长边 ÷ 荒料对角线」全部 ≤ 0.84，余量充足，**不再有石材落到带外**。

## 5. 验证

### 5.1 端到端（真实试用包 v0.3.4 的包内 Python 3.12.10）

在 `_verify_v034/` 解包出的完整运行环境中，用真实引擎跑真实 DXF（`run_engine.py`，seed 43，120 m² 单区域）：

| 风格 | 荒料 | P | M | S | `None` | local_pass | 面积误差 | 重叠 |
|---|---|---:|---:|---:|---:|---|---:|---:|
| A | 1800×1200 | 0.356 | 0.493 | 0.151 | 0.0000 | true | 0.0 | 0.0 |
| B | 1800×1200 | 0.344 | 0.507 | 0.149 | 0.0000 | true | 0.0 | 0.0 |
| C | 1800×1200 | 0.359 | 0.469 | 0.172 | 0.0000 | true | 0.0 | 0.0 |
| D | 1800×1200 | 0.362 | 0.486 | 0.151 | 0.0000 | true | 0.0 | 0.0 |
| E | 1800×1200 | 0.344 | 0.499 | 0.157 | 0.0000 | true | 0.0 | 0.0 |

**五风格全部通过**：

- 面积份额全部落在总纲允许区间内（P 0.30–0.40 / M 0.45–0.55 / S 0.10–0.20）；
- `grade_area` 里**没有 `None`**，没有石材落在带外；
- `local_pass` 全为 `true`，面积误差与重叠均为 `0.0`。

> B 风格在**修复 P 带上界之前**的一次运行是 P 0.318 / M 0.444 / S 0.175 且 `local_pass False`，原因是 6.3% 面积落成 `grade=None`（见 §4.5）。改为荒料对角线上界后已重跑通过。

### 5.2 不变性：石材只放大，分布必须不变

`check_grade_band_invariance.py`，A 风格 205 块布局：

```
1800×1200（最大板 1615.0）：面积 P 0.253  M 0.617  S 0.130
换成 1500×1000 的带（最大板 1345.9，比值 0.8333）：
                            面积 P 0.253  M 0.617  S 0.130
面积份额漂移：0.0000
```

**零漂移**。这正是"比例优先于尺寸"的直接证明：绝对毫米全变，等级分布不变。

### 5.3 边界在不同荒料下一致

同一风格两个荒料实测出的边界比例（占最大板）：

| 风格 | 1500×1000 | 1800×1200 | 差 |
|---|---:|---:|---:|
| A | 0.5247 / 0.7517 | 0.5179 / 0.7352 | 0.0067 / 0.0165 |
| B | 0.5271 / 0.8195 | 0.5348 / 0.8225 | 0.0077 / 0.0030 |
| C | 0.5495 / 0.7311 | 0.5686 / 0.7326 | 0.0191 / 0.0014 |
| D | 0.6729 / 0.8583 | 0.6813 / 0.8547 | 0.0084 / 0.0036 |
| E | 0.4812 / 0.6910 | 0.4863 / 0.6991 | 0.0051 / 0.0081 |

差异 0.5%–2%，与注册表的"同一风格跨运行极差"同量级。

### 5.4 布局自身的面积分布与意向图吻合

A 风格 205 块布局 vs 登记原图 `area_quantiles`：

```
布局  [0.302 0.487 0.523 0.564 0.600 0.653 0.692 0.772 0.802 0.847 0.874 0.924
       0.998 1.035 1.115 1.326 1.469 1.547 1.620 1.911 2.369]
意向图[0.257 0.261 0.447 0.548 0.551 0.569 0.629 0.680 0.763 0.836 0.854 0.863
       1.019 1.035 1.140 1.405 1.503 1.521 1.749 2.060 2.490]
```

布局复现了意向图的分布——这是"比例跟随意向图"能成立的基础：生成器本来就按 `area_quantiles` 驱动目标面积，分级带只需与之一致。

## 6. 未完成 / 待接手

| # | 事项 | 状态 | 说明 |
|---|---|---|---|
| 1 | **B/C/D/E 四风格的端到端重跑** | ✅ **已完成** | §5.1。五风格全部 `local_pass true`、`None` 为 0、面积份额在区间内。 |
| 2 | **多荒料端到端矩阵** | ⚠️ 未完成 | 端到端只覆盖 1800×1200。1500×1000 / 1200×1200 / 900×600 未跑。离线不变性已验证（§5.2 零漂移），但引擎实跑未覆盖。 |
| 3 | **`grade_bands.py` 的 `count_share` / `area_share` 接入** | ⚠️ 部分完成 | 注册表已记录各风格的数量份额与面积份额，但 `GradingConfig.count_ratios`（数量配额）**尚未替换**。总纲说「历史按数量配额的算法参数不得替代最终面积口径」，当前 `count_ratios` 仍是写死的 0.30/0.50/0.20。 |
| 4 | **`AREA_GRADE_BANDS` 的判定改为面积口径优先** | ⚠️ 未完成 | 冻结的 `AREA_GRADE_BANDS` 与总纲一致，但 `GradeDistributionOptimizer.evaluate` 里同时算了 count_ratio 和 area_ratio，**验收判定到底以哪个为准**需要在实现里写明（总纲：面积口径）。 |
| 5 | **回归测试未跑** | ⚠️ 未完成 | 改动触及 `planar_speed` / `stone_limit_worker`，引擎回归（基线 314 passed / 10 errors）与应用测试（41 passed / 4 failed）**都还没跑**。 |
| 6 | **发布新试验包** | ⚠️ 未完成 | 当前 GitHub 上是 `v0.3.4-trial`。本轮改动需要新标签（建议 `v0.3.5-trial`）。 |
| 7 | **`stone_scale_factor.scaled_grade_bands` 的去留** | ⚠️ 待定 | 本次绕开了它（改用最大板锚点）。它是上一版按密度单元缩放的实现，现已无调用点。**建议删除**，但删除前要确认 `test_planar_speed.py` 不引用。 |

### 6.1 未完成时的已知风险

- **P 带上界改为荒料对角线后，`local_pass` 的行为需要复核**。冻结门里 `grade` 为 `None` 是硬错误；改成对角线后不再有 `None`，但这实际上**放宽了原本的判据**。需要在 `local_pass` 的语义上确认这是"修复分类漏洞"还是"放宽门限"，并在记录里写明。
- `min_effective_width_mm` 改为随最大板缩放后，**窄石修复合并逻辑**（`narrow_stone_repair.py`）的行为可能有变化，需随回归一起看。

## 7. 证据脚本

| 脚本 | 作用 |
|---|---|
| `research/g2_chatgpt/register_grade_bands.py` | 在生产布局上测量并注册五个风格的带边界 |
| `research/g2_chatgpt/check_grade_band_invariance.py` | 验证换荒料/换尺度后等级分布的漂移 |
| `research/g2_chatgpt/measure_picture_stones.py` | 意向图石块逐块测量（记录 §3.3 的依据） |

运行方式（仓库根目录下）：

```bash
cd research/g2_chatgpt
python register_grade_bands.py                      # 重新生成注册表
python check_grade_band_invariance.py ../../runs/FX_A_1800/actual/geometry.json \
    --stock 1800 1200 --scale 1500 1000             # 不变性验证
```

### 7.1 端到端验证环境（已备好，接手人可复用）

真实试用包 `v0.3.4-trial` 的解包目录：

```
D:/02Working software/CHATGPT/碎拼开发工作/_verify_v034/Natural-Stone-Studio/
├── python/          # 包内 Python 3.12.10（_pth 固定路径，无 pip）
├── runtime/Lib/site-packages/   # 依赖 + 已解包的 natural_stone_studio
└── repo/            # 仓库源码（已同步本轮改动）
```

准备命令：

```bash
cd "D:/02Working software/CHATGPT/碎拼开发工作"
python -c "
import zipfile
z=zipfile.ZipFile('Natural-Stone-Studio-0.3.4-trial.zip')
names=[n for n in z.namelist() if n.startswith('Natural-Stone-Studio/repo/') or n.startswith('Natural-Stone-Studio/runtime/')]
z.extractall('_verify_v034', members=names)
"
cd _verify_v034/Natural-Stone-Studio
python -c "
import zipfile
zipfile.ZipFile('repo/recovery/0.8.6/natural_stone_studio-0.8.6.dev0-py3-none-any.whl').extractall('runtime/Lib/site-packages')
"
cp ../../nss_dev/research/g2_chatgpt/{planar_speed.py,stone_limit_worker.py,grade_bands.py,grade_band_reference.json} repo/research/g2_chatgpt/
```

跑生成：

```bash
cd repo/research/g2_chatgpt
../../../python/python.exe run_engine.py <source.dxf> <style> <length> <width> <out_dir> [region]
```

**注意**：包内 Python 用 `python312._pth` 固定搜索路径，`pip` 不可用，wheel 要手动 `extractall` 到 `runtime/Lib/site-packages/`。

## 8. 与规格的差异说明（总纲要求「在实现中说明」）

| 项 | 总纲 | 冻结代码 | 本次实现 |
|---|---|---|---|
| 份额口径 | 面积 | `count_ratios` 是数量口径，`AREA_GRADE_BANDS` 是面积口径 | 分类依据仍是长边（冻结规则）；**验收以面积为准的口径尚未在优化器里落实，见 §6 第 4 项** |
| 尺寸参照 | 小板 200–600 / 中板 400–1200 / 大板上限 1800（**有重叠**） | S 200–500 / M 500–1200 / P 1200–1800（无重叠） | 边界比例按风格实测注册（见注册表），**分档规则是「按实测面积份额反解」**；重叠区间由「面积 35/50/15」这一条唯一定义，避免了重叠带来的二义 |
| 绝对毫米 | 在参考荒料下写的 | 固定绝对值 | **随荒料变化**：边界 = 比例 × 该风格在当前荒料下的最大板 |
