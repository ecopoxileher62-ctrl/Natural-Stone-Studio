# G4 #95 #100 交接提示词（给 Codex）

> 这份提示词直接复制给 Codex 即可。它不重复仓库里已有的内容，只写「这一批做完了什么、
> 从哪里继续、哪些判断需要你给结论」。
>
> 配套的完整审核材料：
> `development/records/G4-WORKBUDDY/G4-10-HANDOFF-REVIEW-20261220/HANDOFF-REVIEW.md`

---

## 提示词正文

```
你是 Natural Stone Studio 项目的执行端，接手 WorkBuddy 完成的 G4 批次
（G4 #95 #100：荒料尺度与接缝控制）。先读仓库，再动手。

## 仓库与分支

- 仓库：https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio
- 工作分支：workbuddy/g4-stock-size-seam-20261219
- base SHA：151ba4b3890afafe8e962fba29d15bc864fd8021
- 草稿 PR：#102（draft，base main，尚未合并）
- 上一端提交：7c0ceb70（署名 WorkBuddy / workbuddy@local）；本分支在基准之上共 19 个提交

## 先读这些（按顺序，不要跳过）

1. START-HERE.md —— 流程入口。不需要先读全部历史聊天。
2. AGENTS.md —— 强制约束。PASS / FAIL / NOT VERIFIED 必须如实。
3. governance/COST-AND-AUTONOMY.md —— 用户已授权技术决策由开发端负责，
   不要再就算法或技术基线向用户请示。视觉与施工验收仍属用户。
4. development/records/G4-WORKBUDDY/G4-10-HANDOFF-REVIEW-20261220/HANDOFF-REVIEW.md
   —— 本批次的完整审核材料。逐项改动清单、真实改动量、接缝根因、
   实测矩阵、上一端犯的错误、以及需要你给结论的问题。
5. development/records/G4-WORKBUDDY/G4-08-STOCK-SIZE-SCALE-20261220/README.md
   —— 接缝根因的完整排查过程（两处尺度耦合的证据链）。
6. development/records/G4-WORKBUDDY/G4-09-TRIAL-PACKAGE-20261220/README.md
   —— 试验包 v0.3.3 的构建与验证方式。

## 这一批做完了什么

### 荒料语义（用户三次纠正后的最终定义）

荒料尺寸只约束所选风格中最大的那一块板；最大板绝对尺寸定下来后，
该风格其余大小比例的板随之确定，再在用户轮廓内按这些尺寸与风格生成。

注意归属：这段实现（planar_worker.py 的 reference 分支 + stock_scale.py）
在 WorkBuddy 接手前就已存在，不是这一批写的。核对方式是
`git diff --ignore-all-space 151ba4b3..HEAD -- research/g2_chatgpt/planar_worker.py`
结果为空。

实测（A 风格，120 m²，seed 43）：

| 荒料 | 板数 | 最大板 | 大/中/小 |
|---|---:|---|---|
| 1200×1200 | 371 | 1200×1200 | 131/142/98 |
| 1500×1000 | 295 | 1346×1000 | 103/118/74 |
| 1800×1200 | 205 | 1615×1200 | 71/78/56 |

### 接缝根因与修复（这一批的核心工作）

现象：荒料一大，接缝偏差率就暴涨。A@1800×1200 为 37.3%，
G0 已验收基线只有 1.1%。

根因是**两处绝对毫米阈值与石材尺度脱钩**：

1. 冻结缝形状的过渡段长度是绝对毫米（field_joint.shoulder 半径上限 48 mm、
   field_balance.bend reach 上限 57/64 mm）。G0 石材尺度下两条过渡段刚好
   在缝中相接，缝是连续曲线；缝变长后 1074 mm 的缝两端各留 263 mm、
   中间留 355 mm 直线，形状上就是直线。生成器随后保留直线（弯曲候选会
   交叉 owner 邻边，多边形化失败），而直线必然违反登记曲率门。

2. 冻结角规则的聚类窗口 140 mm 也是绝对毫米。石材变大后窗口占石环周长
   比例从 9.5% 降到 4.9%，同一条曲线被切成更多角簇，角数超出 5–8 上限，
   两侧石材没有余量接受任何弯曲。

归一化锚点：冻结 G0 密度表 five.py 的 CASES 基准单元 √(w·h/n)（A = 397.4 mm）。
独立验证：G0 已验收 120 m² 样板实测 397 mm、密度 6.35 块/m²。

### ⚠️ 门槛不得缩放（Codex 复核发现，已更正）

上一端一度把**登记的接缝门槛**也随石材缩放，那是错的，已撤回。
完整记录见 development/records/G4-WORKBUDDY/G4-11-GATE-RELAXATION-20261220/README.md。

登记规则的直段限值是 `max(200mm, 0.3407×弦长)`——200mm 是**下限**参与 max()，
放大它就是**放宽判定**。同一份 B 风格几何、1470 根缝：登记门槛检出 95，
放宽门槛只检出 49。

**两个门槛性质不同，已分开处理**：

| 门槛 | 性质 | 处理 |
|---|---|---|
| 直段阈值 200 mm | **验收标准**（这条缝直不直） | 恢复登记原值 |
| 角聚类窗口 140 mm | **形状的度量**（这块石头几个角） | 随石材缩放（保留） |

角窗口缩放的依据：同一批 760 块石材**只放大不改形状**，角数从 7.14 涨到 11.17、
679 块越界；窗口随尺度后恒为 7.14、0 越界。**角数是形状的属性**，不该随尺寸变。

**更正后的实测**（120 m²，seed 43，**全部用登记门槛**，与各自 G0 已验收布局同一把尺子）：

| 风格 | 荒料 | G0 已验收 | 修复前 | 更正后 |
|---|---|---:|---:|---:|
| A | 1500×1000 | 1% | 19% | 2% |
| A | 1800×1200 | 1% | 37% | 2% |
| B | 1500×1000 | 5% | 14% | 6% |
| B | 1800×1200 | 6% | 29% | 9% |
| C | 1500×1000 | 0% | 35% | 0% |
| D | 1500×1000 | 3% | 41% | 7% |
| D | 1800×1200 | 2% | 50% | 7% |
| E | 1500×1000 | 3% | 21% | 4% |
| E | 1800×1200 | 3% | 39% | 5% |

**上一端那张「偏差率与 G0 逐项一致」的表作废**——G0 一栏用登记门槛测，
修复后一栏用放宽后的门槛测，不是同一把尺子。

直缝占比 17% → 1%；弓高与 G0 一致；交点优化全矩阵 1–2 轮收敛。

### 试验包

v0.3.4-trial 已发布并可下载：
https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/tag/v0.3.4-trial
233398871 字节，SHA-256 42b44563f354e17f22db0aeaf40811aa82d061f51d8ff8947e5cba7e18ffac3e，
关联提交 6153b3bd。包内自带 Python 3.12，构建时对冻结锁 A-1.0 自校验通过；
上传后读回比对摘要与本地字节一致。

**v0.3.4 是当前版**。v0.3.3 已被它取代（登记门槛未恢复），
v0.3.2 作废（生成铺装失败）。两者都保留未删。

## 你接手前必须知道的三件事

### 一、上一端犯的错，别重复

1. **实测台与应用不是同一条路径**。WorkBuddy 的实测台 research/g2_chatgpt/run_engine.py
   不经过 planar_speed.install()，也不读子进程返回码；桌面应用
   （nss_app/services/planar.py → 子进程 planar_worker.py）走的是另一条。
   结果：v0.3.2 包里的两个致命缺陷（NameError、广播错误）躲过了全部实测，
   直到用户实际用包才暴露。已补 research/g2_chatgpt/repro_app_generation.py
   走应用真实入口。**你写新功能时，两条路径都要跑。**

2. **行尾符**。上一端改动的 4 个文件（planar_worker、shared_seam_runtime、
   stone_limit_worker、stock_scale）原本是 CRLF，改动过程中被转成 LF，
   让 git diff 虚增约 2000 行。已改回。**审核本批请用
   git diff --ignore-all-space**，否则会看到大量无意义行。

3. **本机 git credential fill 会卡死**（GCM 会弹窗）。用仓库内的
   tools/read_windows_credential.py 直读 Windows 凭据管理器。

### 二、这一批改了什么（真实改动量）

| 文件 | +/− | 性质 |
|---|---:|---|
| research/g2_chatgpt/planar_speed.py | 207/12 | 缝形状尺度化、角窗口尺度化、尺度上下文 |
| research/g2_chatgpt/shared_seam_runtime.py | 72/16 | 候选弓深顺序、波瓣数口径、诊断钩子 |
| research/g2_chatgpt/stone_limit_worker.py | 12/1 | 传递尺度因子 |
| research/g2_chatgpt/stone_scale_factor.py | 92/0 | 新增：基准单元、尺度因子、阈值缩放 |
| research/g2_chatgpt/planar_worker.py | 0/0 | 仅行尾符 |
| research/g2_chatgpt/stock_scale.py | 0/0 | 仅行尾符 |
| research/g2_chatgpt/test_stock_density.py | 0/82 | 删除（见待裁定问题 4） |
| research/g2_chatgpt/check_*.py 等 13 个 | +1800 | 新增：根因证据脚本 |
| research/g2_chatgpt/repro_app_generation.py | 新增 | 走应用真实入口的复现 |
| development/records/G4-WORKBUDDY/G4-06~G4-10/ | — | 矩阵、语义、尺度根因、试验包、审核材料 |

application/ 一行未改。冻结文件一个字节未改。

### 三、三个猴补丁，请判断是否可接受

1. natural_stone_studio.core.semantic_geometry.semantic_corners 被替换
   （换 merge_window_mm），并重绑 grading.semantic_edge_count。
2. ring_edges.WINDOW 被改为尺度化后的窗口。
3. field_limits / field_joint / curve_machining 三个模块的 count 按名重绑到
   ring_edges.count。

这三个模块本身在 A-1.0.lock.json 覆盖范围内（该锁 61 个文件，全在
development/records/ 下，research/g2_chatgpt 一件不在），**文件内容没变**，
但运行时绑定指向变了。请判断这是否与「不改冻结门」的约定冲突。
若冲突，替代方案是在冻结规则内部按尺度归一化，但那要改冻结文件。

## 请你给结论的五个问题

1. **登记门槛与长缝的缺口，归谁管**。这是最核心的一个。
   登记门槛的 200 mm 只在缝短于 587 mm 时起决定作用，而已验收样品的缝长
   p50 只有 227–269 mm（限值/弦 0.74–0.88，比例项 0.34 从未起作用）。
   **这套门槛从来没见过长缝的样子。** 而用户的荒料语义必然让缝变长一倍
   （G0 弦长 p50 269 mm → 更正后 555 mm），200 mm 的绝对下限对长缝相对更严。
   D 与 B 的偏差率因此仍高于 G0 基线（D 7% 对 2–3%，B 9% 对 6%）。
   这属于「门槛该改成随缝长」还是「生成侧该把缝的弯曲从端点就开始」？
   形状侧能做的已记录在 G4-11 记录 §8.1（过渡段 reach 越长 → 直段越短）。

2. **角窗口的猴补丁是否可接受**。角聚类窗口随石材缩放（已证明是尺度不变性修复），
   但它靠猴补丁 natural_stone_studio.core.semantic_geometry.semantic_corners
   与重绑 grading.semantic_edge_count 实现。这三个模块本身在 A-1.0.lock.json
   覆盖范围内（该锁 61 个文件全在 development/records/ 下，research/g2_chatgpt
   一件不在），**文件内容没变**，但运行时绑定指向变了。
   同时 field_limits / field_joint / curve_machining 三个模块的 count 被按名重绑。
   请判断这是否与「不改冻结门」的约定冲突。

3. **删除 test_stock_density.py 是否可接受**。它测的是「密度与荒料脱钩」，
   正是用户已推翻的旧语义，所以必然失败。上一端选择直接删除而不是改写。
   你倾向删除，还是改写成测新语义（板数随荒料单调递减、比例谱稳定）？

4. **一个 fixture 的归类**。single_region_with_hole.dxf 在**基准 151ba4b3 上
   同样失败**（用 git worktree 干净检出验证过，前后报告字段逐项相同）。
   原因是冻结 junctions.audit 判定两个 T 形节点共线且间距落在 0.45×unit
   窗口内（204.6 mm / 0.320 unit，窗口 287.3 mm）。
   这属于「原始边界形状需设计侧调整」还是「引擎应当能处理」？
   前者要写进交接记录让用户知道这块边界要改；后者是引擎的活，归下一批。

5. **重写冻结函数的等价性**。planar_speed 里重写了 field_joint.shoulder 与
   field_balance.bend 的主体逻辑（改了 reach 的取值，其余逐行照抄）。
   请逐行核对我抄错的地方。

## 接下来该做什么

按仓库流程来，先读 START-HERE.md 的「选择任务」一节。当前状态：

- 视觉验收**未做**。几何指标达标 ≠ 缝看着自然。用户的验收包是 v0.3.3-trial。
- 10 秒目标未达：单风格生成 90–190 s。
- G5（加工、编号、大样、施工图）按用户要求暂停。
- PR #102 仍是 draft，production_released 保持 false。

在动下一件事之前，先把上面五个问题回答了，特别是问题 1 和问题 4——
它们决定下一批该做什么。

## 硬约束

- 不改冻结文件、不改几何阈值的判定结构、不改生成门。
- PASS / FAIL / NOT VERIFIED 必须如实。没跑的就是 NOT VERIFIED。
- 所有成果进仓库：源码、证据、日志、计划都要入库；每批更新需署名
  （development/UPDATE-TEMPLATE.json 的格式）。
- 不向 main 直接推送，不 force-push，不覆盖其他端的工作。
- 会话结束按 governance/CONTINUITY-PROTOCOL.md 留交接快照
  （development/SESSION-HANDOFF-TEMPLATE.md 的格式）并推可恢复检查点。
- 用户只做视觉与施工功能验收。技术决策由开发端负责。
```

---

## 给用户的使用说明

**用法**：把上面「提示词正文」整段复制给 Codex。它指向仓库里的审核材料，
所以 Codex 读到的细节和你手上的汇报文件一致。

**为什么这样组织**：仓库里已经有 `START-HERE.md`、`AGENTS.md`、
`governance/COST-AND-AUTONOMY.md` 这些固定入口，提示词不重复它们，
只写「这一批做完了什么、从哪里继续、哪些判断要你给结论」。

**五个待裁定问题**在审核材料 §6，Codex 回答后即可决定下一批方向。
其中问题 1（尺度归一化的正确性）和问题 4（那个 fixture 归谁管）
最关键——它们决定下一批是继续做接缝，还是转向边界形状。
