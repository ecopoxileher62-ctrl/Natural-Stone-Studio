# G2-SEAM-REPLAY — WorkBuddy 独立复验双面共享缝与回滚（#64）

WorkBuddy / WorkBuddy Windows / NSS-WB-20261216-G2-REPLAY。父任务 #61，草稿 PR #63，本任务 #64。支持分支 `workbuddy/g2-seam-replay`，基线 main `260e1203e338d7c08b46dbf0266ff9d30426854b`。固定只读副本为 PR #63 提交 `040c3e29dcab6d3f71e0b07db216476bc5363430`（`research/g2-codex-core`）。

## 结论一句话

20 组独立复验全部完成、零异常、零分歧：4 组 `candidate_selected`、16 组 `budget_exhausted`（预算耗尽返回原对象，属预期诊断结果）。未发现核心算法偏差，未修改任何算法、参数、门槛、原图或冻结资产。G2 仍为 NOT VERIFIED，等待 Codex 技术复核。

## 固定输入与只读性

- Codex 源码副本：`codex_baseline/` 五个文件逐字节来自 `040c3e29`，SHA256 见下方与 `SHA256SUMS.txt`；运行期直接调用 worktree 中该提交的 CLI，源码未改一字。
- Codex 基线 HEAD 校验 = `040c3e29dcab6d3f71e0b07db216476bc5363430`。
- 锁定资产以 git blob hash 核对（Windows CRLF 检出会改字节，git 对象身份与 Codex 的 CRLF 归一读取才是权威）：`G0-FIVE-JUNCTIONS/lock.json` `b22dabb3…`、`profiles.json` `fbb21a6d…`、`references/originals/MANIFEST.json` `b8cc64f7…`，main 与基线一致。
- 登记原图 SHA256（来自 MANIFEST，逐组写进报告）：A `be5fdd0e…`、B `b0d1d978…`、C `e607ef4d…`、D `e7180d26…`、E `d14fd9e4…`。五风格独立绑定，未混用。

## 复现 Codex 结论（固定副本）

- `python -m unittest discover -s research/g2 -v`：8/8 PASS。
- `seam_trial.py` 输出与基线 `seam-trial.json` 逐对象一致。
- A 图 `seed 43 / budget 3 / max-area 483000` 输出与基线 `retry.json` 完全一致（`candidate_selected`，第 1 次 forward 超限、第 2 次两面达标）。
- A 图 `seed 43 / budget 3 / max-area 480000` 输出与基线 `rollback.json` 完全一致（`budget_exhausted`，三次失败面依次 forward / reverse / forward）。

## 20 组独立复验

命令模板（预算 3、面积上限 483000 或 480000、面积容差 0，均按 #64 固定）：

```
python research/g2/seam_search.py --style {A-E} --seed {43|44} --budget 3 --max-area-mm2 {483000|480000}
```

5 风格 × 2 种子 × 2 面积上限 = 20 组，每组预算 3，15 分钟上限，未补种子、未选优、未改阈值。原始输出见 `runs/*.json`，命令/环境/耗时/逐项独立校验见 `logs/environment.json`，汇总见 `summary.csv`。

| 结果 | 组数 | 明细 |
|---|---:|---|
| candidate_selected | 4 | A/43/483000（2 次，首败 forward）、B/43/483000（2 次，首败 reverse）、C/43/483000（1 次即中）、E/43/483000（2 次，首败 forward） |
| budget_exhausted | 16 | 全部 seed 44（10 组）、全部 480000（10 组，与 seed44 重叠 4 组）、D/43/483000；三次失败面按各组如实记录 |

C/43/483000 首次候选即两面达标；D/43/483000 三次均超面积，返回原对象。所有选中组的两面面积均 ≤ 上限、outside/uncovered/overlap/area_error 全 0、端点 (600,0) 与 (600,800) 精确保留。

## 独立校验与确定性

运行脚本 `run_replay.py` 对每组报告独立校验：诊断标记、style/seed/budget/max_area 回显、登记原图哈希、尝试序号、端点保全、坐标有限、几何守恒四项为 0（面积超限拒绝组除外，其失败面如实记录）、两面面积上限、结果枚举。任一不符即保留现场并停止——本次零触发。

确定性：20 组各二次重跑，与首次报告逐对象比对，**0 处分歧**。同输入结果一致。

## 边界声明

- 双面区域 1200×800 mm 是固定诊断夹具，全部结果保留 `diagnostic_only: true`；零面积容差只适用于该夹具。
- 双面共享缝检查只证明已实现的局部检查通过；真实有效边数、长直段、曲率自然度、真实 CAD、荒料三层约束、120 m² 均为 NOT VERIFIED。
- 未把候选选中记为整体几何、加工或视觉通过；未晋升实验到产品核心；未改 G1 契约、生产路径或阶段门限。
- 核心算法、风格参数、冻结契约由 Codex 审查；若 Codex 判定偏差，回填 #61。G2 正式技术放行后才能进入 G3。

## 复现命令

```
cd "D:/02Working software/CHATGPT/碎拼开发工作/NSS-support-work"
P="C:/Users/Administrator/AppData/Local/Programs/Python/Python312/python.exe"
"$P" development/records/G2-SEAM-REPLAY/run_replay.py \
  --codex-root "D:/02Working software/CHATGPT/碎拼开发工作/_g2_codex_baseline" \
  --output development/records/G2-SEAM-REPLAY
```
