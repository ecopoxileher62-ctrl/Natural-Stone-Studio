# 署名日志 · G4 荒料尺寸与接缝控制批次

## 条目 1 · 2026-12-19 · WorkBuddy 接手 G4：荒料默认尺寸 1500×1000 与接缝曲率修复

- 执行者：WorkBuddy（当前开发及集成负责人）
- 开发端：WorkBuddy Desktop Windows
- 会话标识：6a39e4af-6f01-44e0-8766-7914dd8a6f3d
- 任务：接手 Codex 额度耗尽前未完成的 G4 工作。落实用户要求的荒料默认尺寸 1500×1000（用户可手改），推进石材尺度／大小分布／接缝控制三项。
- 分支：`workbuddy/g4-stock-size-seam-20261219`，基线 `codex/g4-style-1219@65ca7a51ee01d89b0c3d26dc76c91cbeafae02ff`（Codex 交接检查点），main `258da1a9`
- 关联 Issue/PR：#95、#74、#96、#100、#101

### 改动
1. `application/nss_app/ui/workbench.py` — 默认荒料尺寸 `1800×1200` → `1500×1000`（仅是新项目的回退值；spin 值仍由 `settings` 与用户输入决定，手动修改照旧写回）。
2. `application/benchmark_perf01.py` — 未传参时的兜底尺寸 `(1200,600)` → `(1500,1000)`（原值与 UI 默认不一致，本次统一）。
3. `research/g2_chatgpt/shared_seam_runtime.py`
   - 新增 `shallow_bow()` 候选族：以**最小必要弓深**的正弦缝满足登记曲率门，双向（±）尝试，扰动两侧石材最小。
   - 修复候选拒绝后未回滚 `lines[idx]` 的缺陷：被拒候选原本会残留在布局中，导致后续候选基于一条已被拒绝的缝评估。
   - 新增可选诊断钩子 `NSS_SEAM_TRACE=1`，记录每个候选家族被拒原因（默认关闭，正常运行零开销）。
4. `research/g2_chatgpt/run_engine.py`（新）— 直连冻结引擎的实测台，绕开 Qt 层：同一引擎、同一门限、同一冻结件，只去掉图形外壳，便于测量与复现。
5. `research/g2_chatgpt/extract_boundary.py`（新）— 从带标注的图纸提取闭合边界为干净 DXF（原生读取器会拒绝 TEXT 等非轮廓实体）。
6. `tests/application/test_default_stock_size.py`（新）— 默认值与"用户手改不被覆盖"三项测试。
7. `tests/application/test_import88.py` — 同步默认尺寸断言。
8. `development/records/G4-WORKBUDDY/G4-05-STOCK-SIZE-BASELINE-20261219/` — 实测基线与尺度对照数据。

### 原因
- 用户 2026-12-19 23:23 要求："将荒料的默认尺寸改小一些，改成 1200×1200……用户手动还是可以改"，23:24 改为 `1500×1000`；并指示"按计划执行开发计划"。
- 用户 23:29 指示：必要时出试验包做视觉验证。
- 优先项按用户排序：石材尺度 → 大小分布比例 → 接缝控制；G5 加工/编号/大样/施工图暂停。

### 实际验证
- **环境**：Windows，Python 3.12.10（系统 `Python312`，与冻结锁 A-1.0.lock.json 要求一致：Python [3,12]、numpy 2.2.6、scipy 1.15.3、shapely 2.1.2、Pillow 13.0.0、ezdxf 1.4.5）。冻结锁校验通过：`FROZEN LOCK OK | release = A-field-1.0 | pinned files = 61`（哈希与版本全对）。未安装 Python 3.13，因其版本与冻结锁不符。
- **实测台与桌面一致**：同一 120.00 m² 单区域场地（`development/records/PERF-01/input.dxf`，units=4 mm）、同一 seed 43、同一荒料 1800×1200，引擎给出 A/B/C/D/E = **205/234/155/220/215 块**，与 Codex `STYLE-B-1219/WORKBUDDY.md` 自报的计划值**逐个吻合**（205/234/155/220/215）。据此确认 Codex 对照表中的 760/520/860 块属 `d1695c5` 旧密度数据，非 `65ca7a51` 现行行为；实测台可信。
- **B 风格卡死**：以宁波 input.dxf、B 风格、1800×1200、seed 43 实跑，**92.7 s 完成生成**（234 块，DXF 回读通过，`local_pass=true`），未复现卡死。Codex 声称的 B 修复在现行检查点有效。
- **接缝根因定位**：120㎡ 场地 A 风格 205 块下，全部 167 处未解析共享缝 **100% 命中 `LONG_STRAIGHT_RUN`**。失败缝中位长 495 mm，89% 超过 300 mm；其中纯直线（2 点）缝 A 有 30 条、B 有 56 条。诊断确认：`reselect_seams` 以 `field_joint.cost`（仅几何代价）给接缝形状打分，**不含曲率目标**，故大量选出直缝。
- **候选能力实测**：对真实失败缝，`natural_seam`（风格原生弓深）与自定义浅弓缝**均存在能过曲率门的候选**（浅弓 40/40 通过）。真正卡点是 `valid_owner`——`shallow_bow` 1503 个候选**全部**止于 `owner_or_topology`（0 个止于曲率），即改成弧形后两侧石材越过了荒料旋转适配门。
- **石材余量**：`effective_rectangular_fit` 违规为主；295 块石材中仅 2 块荒料余量 < 30 mm（中位余量 416 mm），说明并非普遍贴限，而是局部约束。
- **测试**：`tests/application` 4 failed / 41 passed / 1 skipped；`research/g2_chatgpt` 302 passed / 0 failed / 10 errors。**与基线逐项对照确认零回归**：基线 `tests/application` 为 5 failed / 40 passed（多出的 1 项即本批次新增测试在基线代码上失败），基线 `research/g2_chatgpt` 同为 302 passed / 10 errors。剩余 4 项失败全部属 G5 加工功能（用户已决定暂停 G5），与本批次无关；10 errors 为 `test_reference_partition.py` 的冻结锁"fresh interpreter"要求所致，该文件单独运行为 6 passed。
- **未验证**：1500×1000 新默认下五风格的完整分布与视觉对照尚未跑完；接缝曲率修复对偏差数的实际改善**未达成**（A 风格 167 → 166，无实质改善）；未出试验包；未做用户视觉验收。

### 成果位置
- 分支 `workbuddy/g4-stock-size-seam-20261219`（基线 `65ca7a51`）。
- 代码：`application/nss_app/ui/workbench.py`、`application/benchmark_perf01.py`、`research/g2_chatgpt/shared_seam_runtime.py`、`research/g2_chatgpt/run_engine.py`、`research/g2_chatgpt/extract_boundary.py`。
- 测试：`tests/application/test_default_stock_size.py`、`tests/application/test_import88.py`。
- 数据：`development/records/G4-WORKBUDDY/G4-05-STOCK-SIZE-BASELINE-20261219/baseline.json`、`scale-by-stock.json`。
- 计划：`development/records/HANDOFF-20261219/RESUME-PLAN.md`（PR #101 草稿）。

### 未解决问题（下一端须先解决）
1. ~~**荒料缩小与降密度在物理上冲突**~~ —— **已解决，见条目 2**。
2. **接缝曲率修复对偏差数的实际改善未达成**（A 风格 167 → 166）。需在"加弓"与"石材不超荒料"之间找到可行解。
3. **10 秒目标未达**：实测 75–108 s/风格（120㎡，单进程）。
4. **B 风格未复现卡死**，但需在南京完整图纸上复测确认。

---

## 条目 2 · 2026-12-20 00:50 起 · 密度与尺度解耦：任意荒料尺寸下保持 G0 视觉效果

- 执行者：WorkBuddy（当前开发及集成负责人）
- 开发端：WorkBuddy Desktop Windows
- 会话标识：6a39e4af-6f01-44e0-8766-7914dd8a6f3d
- 任务：用户指出"荒料尺寸本来就是变量……我要的是在任意荒料尺寸要求下，生成的铺装仍是满足 G0 视觉验收要求的效果，而不是这不行那不行"。据此把密度与尺度彻底解耦。
- 分支：`workbuddy/g4-stock-size-seam-20261219`（基线 `65ca7a51`）
- 关联 Issue/PR：#95、#74、#96、#100、#101、#102

### 用户指示（原文）
> 荒料尺寸本来就是变量，一开始的开发总纲要求就明确了，这个数据会根据用户的要求去定义，不会是一个固定的数据，我设置默认数据也只是根据大多的情况，用户会按照这个默认数据去生成铺装，但也不排除有一些情况下用户会选择用更大或者更小的荒料去生成铺装，我要得是在任意荒料尺寸要求下，生成的铺装仍是满足 G0 视觉验收要求的效果，而不是这不行那不行，如果这样那这个软件开发就是失败的，需要优化。

### 根因（据远端代码与实测定位）
`planar_worker.py` 里有两条密度来源，后者覆盖了前者：
- 第 30 行：`piece_count = round(area * count / (x * y))` —— G0 冻结密度表推出的密度，**与荒料无关**，正是意向图的视觉基准（A/B/C/D/E = 760/520/860/600/700）。
- 第 36 行（`layout == "reference"` 时）：`plan_scale(...)` 的 `piece_count = ceil(area / unit**2)` **覆盖**了上者，其中 `unit = min(length/ref.long, width/ref.short)` 以"最大板须塞进荒料"为尺度上限。**后果是密度被荒料面积绑架**：荒料缩小 → 单元变小 → 块数增加 40%~44%，铺装偏离原图密度。

对照证据：Codex 发布的 `d1695c5`（v0.3.1-trial 的源码）**根本没有这段覆盖**，五风格块数即 760/520/860/600/700，与 G0 冻结密度一致；该覆盖是 `d1695c5` → `65ca7a51` 之间引入的回归。

### 改动
- `research/g2_chatgpt/stock_scale.py`
  - `plan_scale(...)` 新增 `piece_count` 参数：密度由调用方给出，**不再由荒料面积推导**；未传该参数时保持旧行为。
  - 新增 `registered_density(style, area, cases)`：从 G0 冻结密度表取该风格在该面积下的块数，**与荒料无关**。
- `research/g2_chatgpt/planar_worker.py`：`reference` 布局下块数改用 `registered_density(...)`，`plan_scale` 只负责绝对尺度与单块尺寸上限。
- `research/g2_chatgpt/test_stock_density.py`（新，4 项）：固化不变量——密度取 G0 冻结值、块数不随荒料变化、尺度仍随荒料变化（保证石板仍切得下来）、直接调用仍保留旧行为。
- 保留条目 1 的 `shallow_bow` 候选族、回滚修复与诊断钩子。

### 实际验证（120.00 m² 单区域，seed 43，Python 3.12.10，冻结锁 61 文件通过）
| 风格 | 荒料 | 块数 | CV | 大中小 | 分缝偏差 | 单元 |
|---|---|---|---|---|---|---|
| A | 1800×1200 | 760 | 0.4183 | [269,293,198] | 24 | 766 mm |
| A | **1500×1000** | **760** | 0.4157 | [273,287,200] | 22 | 639 mm |
| B | 1800×1200 | 520 | 0.5261 | [213,152,155] | 95 | 717 mm |
| B | **1500×1000** | **520** | 0.5142 | [217,151,152] | 81 | 597 mm |
| C | 1500×1000 | 860 | 0.3099 | [211,442,207] | 8 | 735 mm |
| D | 1800×1200 | 600 | 0.3274 | [122,372,106] | 48 | 740 mm |
| D | **1500×1000** | **600** | 0.3348 | [135,361,104] | 53 | 617 mm |
| E | 1500×1000 | 700 | 0.4099 | [261,211,228] | 64 | 623 mm |

- **密度恒定**：A/B/D 在两种荒料下块数完全相同，且等于 G0 冻结密度。
- **CV 贴近 G0**：G0 登记 A 0.423 / B 0.543 / C 0.308 / D 0.336 / E 0.392；实测两种荒料差值 ≤ 0.012，全部达标。
- **分缝偏差大幅下降**：A 风格由 218 降至 24/22；C 降至 8。
- `test_size_distribution.py` 3 项通过（该文件即以"五个风格看起来一样"为守门用例，验收 CV 常量 A 0.423 等）。
- `test_stock_density.py` 4 项通过。

### 未解决 / 未验证
- **C 风格在 1800×1200 下交点优化未收敛**（900 s 引擎预算耗尽，977 次迭代仍在跑）。同风格 1500×1000 成功。已量明瓶颈：`junctions.audit()` 全局交叉检测 0.74 s/次 × 977 次 ≈ 726 s，占总耗时 83%。桌面端 deadline 为 2300 s，引擎自身 `EXECUTION_BUDGET_SECONDS` 仅 900 s，正在用更大预算复测。**未放行**。
- E 风格 1800×1200 与 C 风格 1800×1200 结果未取得（仍在跑）。
- 接缝曲率修复对偏差数的改善仍未达成（见条目 1）。
- 10 秒目标未达；未出试验包；未做用户视觉验收。
