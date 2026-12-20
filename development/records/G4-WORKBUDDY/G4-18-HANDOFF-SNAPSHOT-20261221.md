# G4 · WorkBuddy 交接快照（2026-12-21）

- 执行者：WorkBuddy｜开发端：WorkBuddy Windows｜实例：user-80593722-a94b-49c4-964b-e43f9cda42df
- 分支：`workbuddy/g4-stock-size-seam-20261219`｜草稿 PR #102｜远端 head：`985f6273c9e110ea3f4f498e0522bf6b815eded3`（已核实 PR head 与本地一致）
- 基线：接手时 `b0da2862…` → 接手登记 `558b59b` → B900 修复 `6bd8d60` → A 诊断+分布对照 `5e15c2d` → 权衡实验 `985f627`
- 写入权：GitHub 连接器只读（写 API 403），本端用本地 git 通道推送，成果已核实远端可读。Codex 已释放源码写入权，单写模式（PROJECT-STATE parallel_product_writes_allowed=false）。Issue 评论 API 403，登记通过仓库文件完成。

## 本轮已完成（3 项用户要求按顺序）

1. **B 900×600 最小有效宽修复（完成）**：seed 43 由 15 处违规→0，P/M/S 过门、原生边界/交点/DXF 围合全通过。根因是布局 thin 约束权重不足，仅对 B 提高 `thin_weight=100`。B 1500×1000、B 1200×1200 回归通过。证据 `G4-16-B900x600-WIDTH-FIX/`。
2. **A 风格 11 条剩余新增分缝（定位完成，未改几何）**：逐条确认 owner 石板满 8 边的拓扑约束，曲线化变 9–11 边超冻结门。需动冻结拓扑，风险高，未擅改。A 的 P/M/S、围合、边界保持通过。证据 `G4-17-A11-SEAM-DIAGNOSIS/`。
3. **荒料利用率与大小分布对照（完成）**：B900 修复前后裁切余量 14.4mm、最大板比 0.971→0.929、分位差 0.175→0.266，P/M/S 仍过门；thin_weight 70 受控实验不足以让 seed 43 过门，保持 100。证据 `G4-18-STOCK-DISTRIBUTION/`。

## 实际修改的产品源码（仅 2 个文件）

- `research/g2_chatgpt/planar_speed.py`：`optimize()` 加可选 `thin_weight`（默认 None→25，冻结目标不变）。
- `research/g2_chatgpt/reference_partition.py`：仅 style B 传 `thin_weight=100`（可用 `NSS_B_THIN_WEIGHT` 覆盖）。

冻结几何、门、节点、曲率、精确旋转裁切、DXF 回读标准均未改；ABCDE 原图、分档边界公式未改。

## 未完成 / 已知问题

- A 的 11 条新增分缝仍是已知残留（138 处总偏差），施工与视觉未放行。
- B900 修复的分布偏差（0.266）是 12 组最高：小板偏大、大板偏小，P/M/S 面积门仍过。
- G5 继续暂停，未发试用包；`production_released` 保持 false。
- 视觉验收（原始 ABCDE 对照）与施工功能验收（可试版本 + CAD/编号/大样/统计）未做，需用户判定。

## 环境 / 复现

- 运行环境：试用包自带 Python 3.12.10 + shapely 2.1.2，`natural_stone_studio` 在 site-packages。
- 脚本需把 worktree 的 G2 源码与冻结 records 置于 sys.path 最前；Windows 多进程 spawn 需 `PYTHONPATH` 继承、生成逻辑 `__main__` 保护。
- 正式回归用 `application/benchmark_perf01.py` 或 `research/g2_chatgpt/planar_worker.generate`（真实引擎入口）。

## 下一条可执行操作（给下一端）

按用户优先级：① 若要解 A 的 11 条，先在冻结拓扑层为满 8 边石板腾出边数余量（T1 边交换/邻缝简化），单独批次、保留 A 已过门项；② 若要减小 B900 分布偏差，从分档/面积分配侧设计（分档边界公式不变），不调低 thin_weight；③ 视觉与施工验收备料（原始 ABCDE 对照 + 可试版本 + CAD/编号/大样/统计）。继续用同一提示词从仓库最新日志接续。
