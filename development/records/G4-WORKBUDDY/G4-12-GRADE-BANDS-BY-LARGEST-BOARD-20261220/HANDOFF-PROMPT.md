# G4-12 交接提示词（复制给下一个开发端）

---

## 你要接手的事

**分支**：`workbuddy/g4-stock-size-seam-20261219`（已推送，PR #102 为草稿）
**最新提交**：见 `git log --oneline -3`
**记录全文**：`development/records/G4-WORKBUDDY/G4-12-GRADE-BANDS-BY-LARGEST-BOARD-20261220/README.md`

上一段开发（WorkBuddy）刚把 **P/M/S 分级带从固定绝对毫米改成随荒料变化的量**，机制已经跑通并通过端到端验证，但**收尾没做完就被叫停了**。你的第一件事是读完上面那份记录，特别是 §4 和 §6。

---

## 一句话背景

用户要求：**P/M/S 的尺寸不是固定的，要随荒料尺寸变化；比例优先于尺寸；比例还要跟随意向图的分布走。**

冻结代码原来写死了 `S 200–500 / M 500–1200 / P 1200–1800`（毫米），荒料一换分布就全乱。现在改成：

```
分档边界 = 该风格在当前荒料下的最大板 × 注册表里的比例
```

注册表在 `research/g2_chatgpt/grade_band_reference.json`，每个风格两个边界比例 + 数量份额 + 面积份额。

---

## 先做这三件事（按顺序）

### 1. 跑回归（最重要，先确认没弄坏别的）

改动动了 `research/g2_chatgpt/planar_speed.py` 和 `stone_limit_worker.py`，**还没跑过任何回归**。

```bash
cd nss_dev
# 引擎回归，基线是 314 passed / 14 skipped / 10 errors
python -m pytest tests/ -q
# 应用测试，基线是 41 passed / 4 failed（4 项失败是暂缓 G5 的既有失败，不是本轮引入）
python -m pytest tests/application/ -q
```

**如果回归结果与基线不一致，先查清楚再往下走**，不要把问题带进下一步。

注意：这四个文件历史上出现过 CRLF/LF 变化导致 diff 虚增约 2000 行，审核请用：

```bash
git diff --ignore-all-space
```

### 2. 补多荒料矩阵（**当前最重要的缺口**）

五个风格在 **1800×1200** 已经端到端跑过并全部通过（见下表），但 **1500×1000 / 1200×1200 / 900×600 都没跑过**。

| 风格 | P | M | S | `None` | local_pass | 面积误差 |
|---|---:|---:|---:|---:|---|---:|
| A | 0.356 | 0.493 | 0.151 | 0.0000 | true | 0.0 |
| B | 0.344 | 0.507 | 0.149 | 0.0000 | true | 0.0 |
| C | 0.359 | 0.469 | 0.172 | 0.0000 | true | 0.0 |
| D | 0.362 | 0.486 | 0.151 | 0.0000 | true | 0.0 |
| E | 0.344 | 0.499 | 0.157 | 0.0000 | true | 0.0 |

**离线不变性已经验证过**（`check_grade_band_invariance.py`：同一批石材换荒料，面积份额漂移 `0.0000`），所以理论上实跑也不会漂。但**实跑没覆盖，实跑为准**——这正是本轮改动最该被证明的地方。

跑法（把 §5.1 的循环扩到别的荒料）：

```bash
cd repo/research/g2_chatgpt
for s in A B C D E; do
 for stock in "1500 1000" "1200 1200" "900 600"; do
  set -- $stock
  rm -rf /tmp/o_${s}_$1
  ../../../python/python.exe run_engine.py /tmp/src_A.dxf $s $1 $2 /tmp/o_${s}_$1 1
  python -c "
import json
d=json.load(open(r'C:/Users/Administrator/AppData/Local/Temp/o_${s}_$1/actual/report.json',encoding='utf-8'))
g=d['grade_area']
ok='OK ' if (0.30<=g['Grade.P']<=0.40 and 0.45<=g['Grade.M']<=0.55 and 0.10<=g['Grade.S']<=0.20 and d['local_pass'] and g.get('None',0)<1e-9) else 'BAD'
print('$s','$1x$2',ok,'P %.3f M %.3f S %.3f None %.4f'%(g['Grade.P'],g['Grade.M'],g['Grade.S'],g.get('None',0)))
"
 done
done
```

**验收标准**（总纲第 20 行）：

- 面积份额 P ∈ [0.30, 0.40]，M ∈ [0.45, 0.55]，S ∈ [0.10, 0.20]
- `grade_area` 里**不能有 `None`**（有就是还有石材落在带外）
- `local_pass` 必须是 `true`
- `area_error_mm2` 必须是 `0.0`

---

## 需要你判断的两个设计问题（记录 §6 第 3、4 项）

这两个不是 bug，是**规格落地口径**没定下来，需要你按总纲判断后写进实现和记录：

### 问题 A：`count_ratios` 要不要换成各风格的实际份额

冻结的 `GradingConfig.count_ratios = {P: 0.30, M: 0.50, S: 0.20}` 是**数量配额**。

总纲第 20 行明说：

> 历史按数量配额的算法参数不得替代最终面积口径。

注册表里已经记了每个风格从意向图实测出来的数量份额和面积份额，但**还没接进去**。

需要决定：是直接用注册表的 `count_share` 替换 `count_ratios`，还是保留数量配额只用于「目标块数分配」、把面积口径单独用于验收。

### 问题 B：验收判定以 count 还是 area 为准

`GradeDistributionOptimizer.evaluate` 同时算了 `count_ratio_by_grade` 和 `area_ratio_by_grade`。总纲说**面积口径**。需要明确 `AREA_GRADE_BANDS` 是唯一的验收判据，`count_ratio` 只做参考提示。

---

## 一个必须先想清楚的风险（记录 §6.1）

把 P 带上界从「最大板」改成「荒料对角线」之后，**实际上放宽了原本的判据**：原来长边超过最大板的石材会判成 `grade=None`（硬错误），现在不会了。

这不是"修复分类漏洞"还是"放宽门限"，取决于业务上怎么定义「最大板」。两种讲法：

- **讲法一**：最大板是「该风格最大板以最佳角度切出」的尺寸，不是单块石板长边的上限，所以原来用最大板当上界本身是 bug，改成对角线是修复。
- **讲法二**：长边超过最大板就该判不合格，现在不判了，是放宽。

你需要判断哪个对，**并在记录里写明**。这个判断会影响后面 G5 的加工和施工，不能糊过去。

---

## 可以顺手清理的

`research/g2_chatgpt/stone_scale_factor.py` 里的 `scaled_grade_bands()` 是**上一版按密度单元缩放的实现**，本轮改用最大板锚点后它已经没有调用点了。

建议删除，但删之前确认 `research/g2_chatgpt/test_planar_speed.py` 不引用它。

---

## 不要动的东西

- **冻结文件**：`development/records/G0-FIVE-JUNCTIONS/*`、`G0-LIVE-REGION/*`、`AB-VISUAL-RESTORE/*`
- **登记的接缝门槛**：`shared_seam_runtime.py` 里的 `long_straight_min_mm` **不能缩放**。它是验收标准下限，缩放它等于放宽门槛。上一轮曾经缩放过，已恢复，详见记录 G4-11。
- **注册表 `grade_band_reference.json`** 是测量结果，不是调参结果。要改它必须用 `register_grade_bands.py` 重新生成，不要手改。

---

## 本轮已经验证通过的（不用重做）

- 端到端：A 风格 1800×1200，面积份额 P 0.356 / M 0.493 / S 0.151，`local_pass true`，面积误差 0.0
- 不变性：同一批石材只放大，等级分布漂移 `0.0000`
- 注册表稳定性：五个风格各 5 个独立生产运行，边界极差 0.002–0.011
- 跨荒料一致性：同一风格两个荒料测出的边界比例差 0.005–0.019

---

## 发布

回归和多荒料矩阵都通过之后，按 `application/build_windows_trial.py` 的既有流程打**新标签** `v0.3.5-trial`（**不要覆盖 `v0.3.4-trial`**），然后更新 PR #102。

发布前请核对记录 §6 的每一项都已完成并在记录里勾掉。
