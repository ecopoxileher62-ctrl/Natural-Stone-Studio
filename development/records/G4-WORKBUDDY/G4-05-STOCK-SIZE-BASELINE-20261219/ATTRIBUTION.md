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
1. **荒料缩小与降密度在物理上冲突**：荒料面积 2.16 m² → 1.50 m²（−31%），块数必然 +40%~44%（A 205→295、B 234→337、C 155→223、D 220→316、E 215→310）。`plan_scale` 以"最大板须完整塞进荒料"为尺度上限（`unit = min(length/ref.long, width/ref.short)`），故荒料越小 → 石板越小 → 越密。**这与用户"偏密、均质、要更大板"的诉求方向相反**，需产品裁定。
2. **接缝曲率修复未见效**：候选能过曲率门，但过不了 `valid_owner`（石材荒料旋转适配）。需在"加弓"与"石材不超荒料"之间找到可行解，方向为：定向搜索同时约束两侧石材的弓深与方位，而非固定候选表。
3. **10 秒目标未达**：实测 75–108 s/风格（120㎡，单进程）。
4. **B 风格未复现卡死**，但需在南京完整图纸上复测确认。
