# 围边重分区与合格小板保留

Codex / Codex Desktop Windows / G0-RETILE-01a26cea，2026-12-13 北京时间。Refs #1 #5 #6 #38。分支 `codex/g0-current-growth-audit`，基线 `4163bd84ba2b5283e93b833e2c65b73aeaf7637b`。全部试验直接读取上一批真实 A-r2/B-r2、6 m² 失败几何。使用候选既有分级和拓扑门，在隔离诊断中操作，没有重跑铺装生成器或写入恢复原包。

## 局部修正

- **A G010 修正。** 保留已验证的 A G001→G003 并集合并，G010 和 G008 重分区。G010 有效宽约 571.50 mm、长宽比由约 3.44 降至 1.96，有效边 7 条。整场已有几何硬错误归零，闭合检查通过，内部四岔为 0。
- **B 围边两块可重分区。** B-guard 的 G010/G008 重新分区后，两块有效宽约 727.51 和 364.18 mm，长宽比约 1.51 和 2.48，闭合和覆盖正确。后续采用级配更有潜力的 B-area 路径，在保留原合格小板的前提下重新分区 G014/G007，随后用节点化共享缝重建解决 G001/G005。整场已有几何硬错误归零。
- **B 小板保留。** 原有 G006、G008、G009、G012 四块合格小板的 WKB 与原始 B-area 完全一致。清理阶段被并入 G013 的第十块小板由生长跟踪记录按原形恢复，也逐字节一致。G013 剩余石材仍可通过原分级规则。恢复后 S 面积由 6.88% 升至 8.30%，后续修复保持五块小板原形。

首轮自由切线有通过单块检查的组合，但候选旧 owner-aware 拓扑按相同端点配对，新的 T 接点会把其中一侧的段切开，使另一侧整段无法配对，整场闭合失败。第二轮只复用先前送整场复核的四条切线，使用最近的现有轮廓顶点做两端锚定，以 80 mm 为审计上限。三个目标均找到完全闭合的局部改进。B 剩余 G001 直接锚定缺乏合适节点，转用软件已有的节点化共享缝构造器，在不改邻板多边形的情况下通过整场检查。严禁把首轮不闭合的候选用于预览交付。

## 级配与正式样板状态

| 最终 6 m² 小样 | P 面积 | M 面积 | S 面积 | 现有几何硬错 | 小板聚集 |
|---|---:|---:|---:|---:|---|
| A，局部切分后补一块 S | 44.29% | 54.11% | 1.61% | 0 | 无 |
| B，原形恢复 S 并重切剩余 G001 | 33.52% | 58.18% | 8.30% | 0 | G009 |

从超额档位补一块 S 的固定试验，A 取得一块合格 S 并维持闭合，B 的 108 个切法均未过单块或两块连通约束。该试验首个调用因诊断工具错误读取空共享线段，在实际切分前停止；修正后两图各执行一批，保留最初退出日志。B 仍需把至少约 0.191 m² 的中板面积重新分配、同时缓解 G009 小板聚集；A 的大板占比仍超，且小板还差约 0.5036 m² 才达到 10%。这些是固定小样的几何与级配指标，不代表加工、施工图或当前原图的视觉门。

两张图的级配仍未通过，正式 120 m² 没有启动。当前成果是隔离的局部修正及失败样本，尚未形成可试用生成路径。下一端不要扩同一切线候选集，应从生成期预留分散的小板区入手，并复用本批确证的节点化局部协调。A 可从 [修复后几何](A-extra-small-geometry.json) 重放，B 从 [保留五块 S 的几何](B-next-noded-geometry.json) 重放。

## 复现与交接

依赖同前批，先读 [G0-GROWTH](../README.md)。在仓库根操作。初轮各目标最多 3 个非 S 邻板，每组最多 27 切线，最多 4 次整场检查；锚定轮复用该目标的前一轮全场候选。其余次数与停止规则见 #6 的实验记录。以下命令依序运行，路径参数指向经回收工具校验后的只读 0.8.6 解包。命令分别限制 35 秒，原形恢复及最终复核限制 15 秒。

```text
python development/records/G0-GROWTH/retile/replay.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev A development/records/G0-GROWTH/retile
python development/records/G0-GROWTH/retile/replay.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev A development/records/G0-GROWTH/retile --anchored
```

前两条分别对 `B-rim` 和 `B-grade` 重复。再执行：

```text
python development/records/G0-GROWTH/retile/restore_small.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev development/records/G0-GROWTH/retile
python development/records/G0-GROWTH/retile/replay.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev B-next development/records/G0-GROWTH/retile --anchor-direct
python development/records/G0-GROWTH/retile/replay.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev B-next development/records/G0-GROWTH/retile --noded
python development/records/G0-GROWTH/retile/add_small.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev development/records/G0-GROWTH/retile A
python development/records/G0-GROWTH/retile/add_small.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev development/records/G0-GROWTH/retile B
python development/records/G0-GROWTH/retile/verify_outputs.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev development/records/G0-GROWTH/retile
```

[最终重放核验](verification.json)直接从实际石材几何重建唯一共享缝并计算面积，不依赖 SVG。报告 JSON 和 `.txt` 保存每一轮退出码、候选和硬错。`*-diagnostic.svg` 来自真实几何，仅作诊断。候选 SHA 和写入权见 #6 交接；撤回可 revert 本批或关闭草稿。
