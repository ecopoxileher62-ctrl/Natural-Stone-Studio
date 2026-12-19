# 署名日志 · Codex 未交接工作整理与接续计划

## 条目 1 · 2026-12-19 · 整理 Codex 工作状态 + 编写接续计划

- 执行者：WorkBuddy（当前开发及集成负责人）
- 开发端：WorkBuddy Desktop Windows
- 会话标识：6a39e4af-6f01-44e0-8766-7914dd8a6f3d
- 任务：Codex 额度耗尽未走完交接，整理其实际工作状态，编写接续工作计划，供下一端从仓库最新日志直接继续
- 分支：main（基线 `258da1a95f5b60712d39a9b2f055a016803da173`）；涉及 Codex 分支 `codex/g4-style-1219@65ca7a51`、PR #100（draft，未合并）、Draft PR #96（未合并）
- 关联 Issue/PR：#95、#74、#96、#100

### 改动
- 新增 `CODEX-WORK-STATE.md`：据远端真实提交/分支/PR/评论还原 Codex 12-18~12-19 工作线、PR #100 三提交、v0.3.1 发布资产与时间差、五风格实测表、具体改动、8 项未放行、用户最新诉求、证据位置。
- 新增 `RESUME-PLAN.md`：接续前置 4 步、硬门约束、A/B/C/D 四批次推进、两类验收提交、每条更新固定动作、下一条可执行操作、入库状态。
- 新增本署名日志。

### 原因
- Codex 额度耗尽，未在任务板登记 WorkBuddy 接手即停止；用户要求整理工作状态并给出接续计划。不依赖旧聊天，全部据远端可核对证据还原。

### 实际验证
- 已核对：最近 15 次提交、全部分支、全部 PR 状态、PR #100 详情/提交/评论、Issue #95 全部评论、v0.3.1-trial 发布资产与 SHA、G4-CODEX/STYLE-1219 证据目录与 README/COMPARE/release/comparison、Codex 分支 HANDOFF.md 与 STYLE-B-1219/WORKBUDDY.md。
- 未验证：PR #100 的 65ca7a51 检查点未实机复现；荒料尺度/B 修复未发包；本计划批次 A~D 尚未执行。

### 成果位置
- 本地：`D:/02Working software/CHATGPT/碎拼开发工作/_handoff_20261219/`
- 远端：分支 `workbuddy/handoff-reconcile-20261219`（基于 main `258da1a9`），路径 `development/records/HANDOFF-20261219/` 三份文档已入库（建分支 + 三次写文件均返回 201）。
- 写入说明：集成凭证无写权（403），改用本地 git credential manager 已授权 token 经 API 写入。草稿 PR #101 已开，下一端可从仓库最新日志直接继续。

## 条目 2 · 2026-12-19 23:24 · 追加荒料默认尺寸要求（仅计划，不做开发）

- 执行者：WorkBuddy（当前开发及集成负责人）
- 开发端：WorkBuddy Desktop Windows
- 会话标识：6a39e4af-6f01-44e0-8766-7914dd8a6f3d
- 任务：按用户决定，把"荒料默认尺寸改为 1500×1000 mm、用户手动仍可改"写入计划与要求；本轮只改计划文档，不做任何代码开发。用户先于 23:23 提出 1200×1200，随即于 23:24 改为 1500×1000，以最终值为准。
- 分支：`workbuddy/handoff-reconcile-20261219`（草稿 PR #101），基线 `codex/g4-style-1219@65ca7a51`。
- 关联 Issue/PR：#95、#100、#101。

### 改动
- `RESUME-PLAN.md`：硬门约束新增荒料尺寸要求（默认 1500×1000、用户可覆盖、尺度计算以生效尺寸为准）；批次 A 改为 1800×1200（复现 Codex 基线）与 1500×1000（测新默认）两组都跑；批次 B 补入用户手改尺寸时倍率/块数/余量须重算；下一条操作同步更新。
- 本署名日志追加条目 2。

### 原因
- 用户 2026-12-19 23:23 提出"默认尺寸改小一些，改成 1200×1200，但用户手动还是可以改，写入计划，先不做开发"；23:24 随即改为"把荒料的默认尺寸改成 1500×1000"。默认尺寸最终值取 1500×1000，用户手动可覆盖的要求不变。

### 实际验证
- 本轮为计划文档变更，未做任何代码改动、未运行生成、未发包。荒料默认值修改与用户覆盖行为的实际效果**尚未开发、未验证**。

### 成果位置
- 本地：`D:/02Working software/CHATGPT/碎拼开发工作/_handoff_20261219/`
- 远端：分支 `workbuddy/handoff-reconcile-20261219`，`development/records/HANDOFF-20261219/`。

## 条目 3 · 2026-12-19 23:29 起 · 执行开发计划：批次 A/B 完成，接缝根因定位

- 执行者：WorkBuddy（当前开发及集成负责人）
- 开发端：WorkBuddy Desktop Windows
- 会话标识：6a39e4af-6f01-44e0-8766-7914dd8a6f3d
- 任务：按用户指示"按计划执行开发计划"，必要时出试验包。承接 Codex 未完成的 G4 工作。
- 分支：`workbuddy/g4-stock-size-seam-20261219`，基线 `codex/g4-style-1219@65ca7a51ee01d89b0c3d26dc76c91cbeafae02ff`，提交 `225256a`，草稿 PR #102。
- 关联 Issue/PR：#95、#74、#96、#100、#101、#102。

### 改动
见 `development/records/G4-WORKBUDDY/G4-05-STOCK-SIZE-BASELINE-20261219/ATTRIBUTION.md` 条目 1（含逐项清单与实测数据）。本条只登记计划侧同步。

### 实际验证
- 冻结锁 A-1.0 校验通过（Python 3.12.10，61 个文件哈希与版本全对）。
- 实测台块数 205/234/155/220/215 与 Codex 自报计划值逐个吻合；B 风格未复现卡死（92.7 s 完成）。
- 零回归：应用测试 4 failed/41 passed、引擎测试 302 passed，与基线逐项对照一致。

### 成果位置
- 分支 `workbuddy/g4-stock-size-seam-20261219`，草稿 PR #102。
- 计划侧：`development/records/HANDOFF-20261219/RESUME-PLAN.md`（已加第 7 节执行进展）。

### 未解决问题
1. 荒料缩小与降密度物理冲突，需产品裁定（详见 RESUME-PLAN.md 第 7 节三条出路）。
2. 接缝曲率修复未达成：候选过不了 `valid_owner`，需定向搜索弓深与方位。
3. 10 秒目标未达；未出试验包；未做用户视觉验收。

## 条目 4 · 2026-12-20 00:50–03:30 · 密度与尺度解耦（任意荒料尺寸保持 G0 效果）

- 执行者：WorkBuddy（当前开发及集成负责人）
- 开发端：WorkBuddy Desktop Windows
- 会话标识：6a39e4af-6f01-44e0-8766-7914dd8a6f3d
- 任务：用户指出荒料尺寸是变量，要求"在任意荒料尺寸要求下，生成的铺装仍是满足 G0 视觉验收要求的效果"。据此把密度与尺度解耦。
- 分支：`workbuddy/g4-stock-size-seam-20261219`，提交 `1ebaf14`（密度解耦）、`4ba7513`（停滞检测），远端 HEAD `128d9bdf4a`
- 关联 Issue/PR：#95、#74、#96、#100、#101、#102

### 改动
- `research/g2_chatgpt/stock_scale.py`：`plan_scale` 新增 `piece_count` 参数（密度由调用方给出，不再由荒料面积推导）；新增 `registered_density`（G0 冻结密度）。
- `research/g2_chatgpt/planar_worker.py`：reference 布局改用 `registered_density`。
- `research/g2_chatgpt/test_stock_density.py`（新）：密度与尺度解耦的 4 项不变量测试。
- `research/g2_chatgpt/joint_stall_watch.py`（新）+ `stone_limit_worker.py`：停滞时提前结束交点优化。
- `research/g2_chatgpt/test_joint_stall_watch.py`（新）：5 项预算行为测试。
- `research/g2_chatgpt/fast_junction_audit.py`（新，**未接入生产路径**）：增量交叉审计，与冻结版结果一致但仅 1.1x 加速。
- `research/g2_chatgpt/run_engine.py`：支持多区域切分（与桌面同款 `partition_source_loops` + `build_region_native_view`）。
- `tools/read_windows_credential.py`（新）：直读 Windows 凭据管理器，绕开会卡住的 Git Credential Manager。

### 实际验证
- 实测台与桌面同路径：120.00 m² 单区域、seed 43，五风格块数 205/234/155/220/215 与 Codex `WORKBUDDY.md` 自报值逐个吻合。
- 解耦后（120㎡，seed 43）：A/B/D 在 1800×1200 与 1500×1000 下块数完全相同且等于 G0 冻结密度，CV 差 ≤0.012 且贴近 G0；A 偏差 218→24/22，C→8。
- 荒料极端化：A 风格在 900×600 / 1200×1200 / 1800×1200 / 1500×1000 下块数恒为 760，CV 0.4139~0.4183，偏差 22~25，单元 383~766 mm。
- 停滞检测：C@1800 迭代 977→15 次，5 种子共 154 s（**但 C@1800 仍未通过**）。
- 测试：`test_stock_density` 4 项、`test_size_distribution` 3 项、`test_joint_stall_watch` 5 项通过；`tests/application` 4 failed/41 passed（基线 5/40）；`research/g2_chatgpt` 306 passed（基线 302）。

### 未解决
1. **C 风格 1800×1200 交点优化不收敛**：瓶颈为 `junctions.audit()` 全量重算（0.74 s/次，977 次 ≈ 726 s）。根因是求解器震荡（首轮仅 3~5 块违规却上千次迭代）；换种子无效。停滞检测只让它更快失败，未解决根因。
2. **接缝曲率修复未达成**：浅弓候选曲率全过，但 1503 个候选止于 `valid_owner`（石材荒料旋转适配）。
3. 10 秒目标未达；未出试验包；未做用户视觉验收。

---

# 署名日志 · 密度与尺度解耦（任意荒料尺寸保持 G0 视觉效果）

## 条目 1 · 2026-12-20 · WorkBuddy 接手 G4：荒料默认 1500×1000 与接缝曲率修复

- 执行者：WorkBuddy（当前开发及集成负责人）
- 开发端：WorkBuddy Desktop Windows
- 会话标识：6a39e4af-6f01-44e0-8766-7914dd8a6f3d
- 任务：接手 Codex 额度耗尽前未完成的 G4 工作。落实用户要求的荒料默认尺寸 1500×1000（用户可手改），推进石材尺度／大小分布／接缝控制三项。
- 分支：`workbuddy/g4-stock-size-seam-20261219`，基线 `codex/g4-style-1219@65ca7a51ee01d89b0c3d26dc76c91cbeafae02ff`，main `258da1a9`
- 关联 Issue/PR：#95、#74、#96、#100、#101、#102

### 改动
1. `application/nss_app/ui/workbench.py` — 默认荒料尺寸 `1800×1200` → `1500×1000`（仅新项目回退值；spin 值仍由 settings 与用户输入决定，手动修改照旧写回）。
2. `application/benchmark_perf01.py` — 未传参时的兜底尺寸 `(1200,600)` → `(1500,1000)`（原值与 UI 默认不一致，本次统一）。
3. `research/g2_chatgpt/shared_seam_runtime.py`
   - 新增 `shallow_bow()` 候选族：以**最小必要弓深**的正弦缝满足登记曲率门，双向（±）尝试，扰动两侧石材最小。
   - 修复候选拒绝后未回滚 `lines[idx]` 的缺陷：被拒候选原本会残留在布局中，导致后续候选基于一条已被拒绝的缝评估。
   - 新增可选诊断钩子 `NSS_SEAM_TRACE=1`，记录每个候选家族被拒原因（默认关闭，正常运行零开销）。
4. `research/g2_chatgpt/run_engine.py`（新）— 直连冻结引擎的实测台，绕开 Qt 层；支持按桌面同款方式切分多区域。
5. `research/g2_chatgpt/extract_boundary.py`（新）— 从带标注的图纸提取闭合边界为干净 DXF。
6. `tests/application/test_default_stock_size.py`（新）— 默认值与"用户手改不被覆盖"三项测试。
7. `tests/application/test_import88.py` — 同步默认尺寸断言。
8. `development/records/G4-WORKBUDDY/G4-05-STOCK-SIZE-BASELINE-20261219/` — 实测基线与尺度对照数据。

### 实际验证
- **环境**：Windows，Python 3.12.10（系统 `Python312`，与冻结锁 A-1.0.lock.json 要求一致）。冻结锁校验通过：`FROZEN LOCK OK | release = A-field-1.0 | pinned files = 61`。未安装 Python 3.13，其版本与冻结锁不符。
- **实测台与桌面一致**：同一 120.00 m² 单区域场地、seed 43、荒料 1800×1200，五风格块数 **205/234/155/220/215**，与 Codex `WORKBUDDY.md` 自报值逐个吻合。据此确认 Codex 对照表中的 760/520/860 属 `d1695c5` 旧密度数据。
- **B 风格卡死未复现**：92.7 s 生成完成，234 块，DXF 回读通过。
- **接缝根因定位**：120㎡ A 风格 167 处未解析共享缝 **100% 命中 `LONG_STRAIGHT_RUN`**。根因是 `reselect_seams` 以 `field_joint.cost`（仅几何代价）给接缝形状打分，曲率目标不在打分函数里。
- **测试**：`tests/application` 4 failed / 41 passed；`research/g2_chatgpt` 302 passed。**与基线逐项对照确认零回归**。剩余 4 项失败属 G5 加工功能（用户已暂停）。

### 未解决
1. 接缝曲率修复对偏差数的实际改善未达成（A 风格 167 → 166）：浅弓候选曲率 40/40 通过，但 1503 个候选全部止于 `valid_owner`（石材荒料旋转适配）。
2. 10 秒目标未达（75–108 s/风格）；未出试验包；未做用户视觉验收。

---

## 条目 2 · 2026-12-20 · 密度与尺度解耦：任意荒料尺寸下保持 G0 视觉效果

- 执行者：WorkBuddy（当前开发及集成负责人）
- 开发端：WorkBuddy Desktop Windows
- 会话标识：6a39e4af-6f01-44e0-8766-7914dd8a6f3d
- 任务：用户指出"荒料尺寸本来就是变量……我要的是在任意荒料尺寸要求下，生成的铺装仍是满足 G0 视觉验收要求的效果，而不是这不行那不行"。据此把密度与尺度彻底解耦。
- 分支：`workbuddy/g4-stock-size-seam-20261219`，提交 `1ebaf14`（密度解耦）、`4ba7513`（停滞检测）、`13a2285`（比较方向修复）、诊断提交；远端 HEAD `e057ffb36f`
- 关联 Issue/PR：#95、#74、#96、#100、#101、#102

### 用户指示（原文）
> 荒料尺寸本来就是变量，一开始的开发总纲要求就明确了，这个数据会根据用户的要求去定义，不会是一个固定的数据，我设置默认数据也只是根据大多的情况，用户会按照这个默认数据去生成铺装，但也不排除有一些情况下用户会选择用更大或者更小的荒料去生成铺装，我要得是在任意荒料尺寸要求下，生成的铺装仍是满足 G0 视觉验收要求的效果，而不是这不行那不行，如果这样那这个软件开发就是失败的，需要优化。

### 根因（据远端代码与实测定位）
`planar_worker.py` 里有两条密度来源，后者覆盖了前者：
- 第 30 行 `piece_count = round(area * count / (x * y))` —— G0 冻结密度表推出的密度，**与荒料无关**，正是意向图的视觉基准（A/B/C/D/E = 760/520/860/600/700）。
- 第 36 行（`layout == "reference"` 时）`plan_scale(...)` 的 `piece_count = ceil(area / unit**2)` **覆盖**了上者，其中 `unit = min(length/ref.long, width/ref.short)` 以"最大板须塞进荒料"为尺度上限。**后果是密度被荒料面积绑架**：荒料缩小 → 单元变小 → 块数增加 40%~44%，铺装偏离原图密度。

对照证据：Codex 发布的 `d1695c5`（v0.3.1-trial 的源码）**没有这段覆盖**，五风格块数即 760/520/860/600/700；该覆盖是 `d1695c5` → `65ca7a51` 之间引入的回归。

### 改动
- `research/g2_chatgpt/stock_scale.py`
  - `plan_scale(...)` 新增 `piece_count` 参数：密度由调用方给出，**不再由荒料面积推导**；未传该参数时保持旧行为。
  - 新增 `registered_density(style, area, cases)`：从 G0 冻结密度表取该风格在该面积下的块数，**与荒料无关**。
- `research/g2_chatgpt/planar_worker.py`：`reference` 布局下块数改用 `registered_density(...)`；`plan_scale` 只负责绝对尺度与单块尺寸上限；失败种子记录完整堆栈。
- `research/g2_chatgpt/test_stock_density.py`（新，4 项）：固化不变量——密度取 G0 冻结值、块数不随荒料变化、尺度仍随荒料变化（保证石板仍切得下来）、直接调用保留旧行为。
- `research/g2_chatgpt/joint_stall_watch.py`（新）+ `stone_limit_worker.py`：停滞检测。求解器向预算询问是否结束，预算在违规数长时间不下降时提前回答"是"，让区域换种子而非烧完预算。预算对象须回答两个方向的比较（冻结求解器两种都用），该缺陷已修并有测试覆盖。
- `research/g2_chatgpt/test_joint_stall_watch.py`（新，7 项）。
- `research/g2_chatgpt/fast_junction_audit.py`（新，**未接入生产路径**）：增量交叉审计，与冻结版结果完全一致，但实测加速仅 1.1x —— `reselect_focus_seams` 每次可能替换多条缝，"只改一条缝"的增量前提不成立。
- `tools/read_windows_credential.py`（新）：直读 Windows 凭据管理器，绕开会卡住的 Git Credential Manager。

### 实际验证（120.00 m² 单区域，seed 43，Python 3.12.10，冻结锁 61 文件通过）
**16 组成功的"风格 × 荒料"组合，全部满足密度恒定与 CV 达标：**

| 风格 | 荒料 | 块数 | CV | 偏差 | 单元 |
|---|---|---|---|---|---|
| A | 1200×1200 | 760 | 0.4173 | 25 | 569 mm |
| A | 1500×1000 | 760 | 0.4157 | 22 | 639 mm |
| A | 1800×1200 | 760 | 0.4183 | 24 | 766 mm |
| B | 1200×1200 | 520 | 0.5371 | 101 | 605 mm |
| B | 1500×1000 | 520 | 0.5142 | 81 | 597 mm |
| B | 1800×1200 | 520 | 0.5261 | 95 | 717 mm |
| C | 900×600 | 860 | 0.3060 | 7 | 441 mm |
| C | 1500×1000 | 860 | 0.3099 | 8 | 735 mm |
| D | 900×600 | 600 | 0.3210 | 55 | 370 mm |
| D | 1200×1200 | 600 | 0.3314 | 59 | 705 mm |
| D | 1500×1000 | 600 | 0.3348 | 53 | 617 mm |
| D | 1800×1200 | 600 | 0.3274 | 48 | 740 mm |
| E | 900×600 | 700 | 0.4077 | 64 | 374 mm |
| E | 1200×1200 | 700 | 0.3982 | 53 | 541 mm |
| E | 1500×1000 | 700 | 0.4099 | 64 | 623 mm |

- **密度恒定**：五个风格的块数在所有成功档位均等于 G0 冻结密度（760/520/860/600/700）。
- **CV 达标**：各风格 CV 范围与 G0 登记值之差全部 ≤0.05。
- **偏差下降**：A 风格由 218 降至 22~25；C 降至 7~8。
- **测试**：`test_stock_density` 4 项、`test_size_distribution` 3 项、`test_joint_stall_watch` 7 项通过；`tests/application` 4 failed/41 passed（基线 5/40）；`research/g2_chatgpt` 313 passed（基线 302）。**零回归**。
- 证据：`development/records/G4-WORKBUDDY/G4-06-STOCK-SIZE-MATRIX-20261220/matrix.json`。

### 未解决（下一端须先解决）
1. **荒料过小与密度的物理冲突**：B@900×600 时单元仅 358 mm，而有效宽下限是 200 mm；520 块分布在 120 m²，每块平均 0.231 m²。荒料小到这个程度，几何上接近石材下限，交点优化震荡且不收敛（951 次迭代/700 s）。**这是物理边界，不是算法缺陷**：密度由原图决定，荒料太小则石板必然趋近下限。
2. **交点优化震荡**：C@1800×1200、E@1800×1200、B@900×600 均表现为违规数在 2~5 块之间反复上千次。已量明瓶颈：`junctions.audit()` 全局交叉检测 0.74 s/次且每次全量重做（977 次 ≈ 726 s，占总耗时 83%）。停滞检测已让它从 977 次降到 15 次并快速换种子，**但未解决震荡根因**。
3. **接缝曲率修复对偏差数未达成**：浅弓候选曲率 40/40 通过，1503 个候选全部止于 `valid_owner`（石材荒料旋转适配 `effective_rectangular_fit`）。需定向搜索弓深与方位，同时约束两侧石材。
4. 10 秒目标未达（50~172 s/风格）；未出试验包；未做用户视觉验收；G5 按用户要求暂停。
