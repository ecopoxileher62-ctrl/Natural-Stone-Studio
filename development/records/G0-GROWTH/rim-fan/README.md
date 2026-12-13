# B 围边邻区预留及 A/B 技术复核

Codex / Codex Desktop Windows / G0-B-RIM-FAN-01a26cea，2026-12-13 北京时间。Refs #5、#6、#38。分支 `codex/g0-current-growth-audit`，本批基线 `e612bcdfe4f2524d64a11e0ff6ff94c3dc12521d`。所有几何从已校验回收候选及当前 B-r2/A-r2 的真实 6 m² 归档样例读取。只在联合区域候选阶段试验，未写入恢复包或生成主流程。

## B G009 聚集解除

初始 G009 的非 S 邻板为 G004、G011，S 邻板为 G006、G012。先试 G002/G004/G005 三板共节点预分区，各候选 G002 都拉成长条（18/18 拒绝）。再冻结 G002，以北向折曲缝按面积分 G004/G005，12 组均因为两板长宽比超限失败。侧向围边的 12 组有 9 组生成两个区域，3 组没能闭合分成两个区域；得到一个有量测依据的可校准方向。

同一西侧出界点附近，原两件长度约 1136、639 mm。按长宽比上限 2.6，联合区面积不足以在两个原长度下同时给足有效面积。校准仅构造一条缝：将靠 G009 的西侧弦长缩短 30 mm，按两个实测长度对应的可行面积区间中值分配面积。最终 G004、G005 都通过 M 级检查，长宽比分别 2.5667、2.4803。两块均与 G009 接缝，G009 现在有 G004、G005、G011 三个非 S 邻块以及原两个 S 邻块。整场无小板聚集、闭合错误、四岔、覆盖缺口或重叠。

B 的五块原有合格小板及后来新增的两块 S 均逐字节保留，原面积级配 P/M/S 仍为 33.52% / 54.44% / 12.04%。本轮不编辑 A，并从保存几何独立复核 A 原面积级配 38.69% / 51.31% / 10.0015%、几何和小板分散。A 的 S 比例仍贴近下限，不能由此推断跨边界生成性能。

[B 实际重分区](B-calibrated-geometry.json) · [单次校准及整场结果](calibrated.json) · [三板候选失败](fan.json) · [北向候选失败](area-seam.json) · [侧向候选失败](side-seam.json)。各试验均遵守 #6 的固定候选上限，未重跑铺装生成器或扫描种子。

## 小样 CAD 实测与仍未放行项

| 小样 | 实际 DXF 回读 | 有效边数大于 8 的块 |
|---|---|---:|
| A | 13 块均闭合且编号唯一，22 根独立内缝，层色正确，无重复或部分重叠 | 6/13 |
| B | 原始输出拒绝；输出层精度节点化后 18 块均闭合且编号唯一，39 根独立内缝，层色正确，无重复或部分重叠 | 11/18 |

B 初始 DXF 的真实读图器发现一处约 6.52×10⁻¹³ mm² 的多余面没有编号。仅跳过该数值微面仍然失败，因为它对应约 40.32 mm 的缝长差，而既有容差为 0.2 mm。试验在**导出层**按审计器采用的 10⁻⁶ mm 网格统一节点化并重建共享缝，最大单块面积差约 0.00102 mm²，B 原模型哈希与已锁小板不变。真实删除 M06 编号的临时反例仍被拒绝。当前仅验证这一输出层诊断方法，产品导出代码尚未接入。

[A 实际核验](A-technical.json) · [B 原始导出失败](B-technical.json) · [数值微面定位](dxf-replay-failure.json) · [B 精度重建和漏号反例](dxf-precision.json)。DXF 文件按原字节存储，大小和 SHA-256 见对应报告，以供复现；仅为技术诊断。

现有小样的几何、级配、分散和诊断 DXF 均已达到本次专项检查目标，V2.0 完整技术门尚未通过。两图仍有超出总纲允许范围的多边板，且候选邻区预留、节点化输出仍待进入可复现生成主流程。正式 **120 m² 尚未运行**。没有把本批诊断输出用作正式视觉/施工验收，也没有使用虚构厂商荒料进行加工放行。

## 复现与接续

Windows、Python 3.12.16、NumPy 2.2.6、Shapely 2.1.2、ezdxf 1.4.5，沿用 [G0-GROWTH](../README.md)。从仓库根运行，参数为已用 `tools/verify_recovery.py --extract` 验证的只读 0.8.6 解包。对照三板、北向、侧向每次最多 45 秒；单次校准最多 30 秒；各 DXF 检查最多 25 秒。

```text
python development/records/G0-GROWTH/rim-fan/fan.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev
python development/records/G0-GROWTH/rim-fan/area_seam.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev
python development/records/G0-GROWTH/rim-fan/area_seam.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev --side
python development/records/G0-GROWTH/rim-fan/calibrate.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev
python development/records/G0-GROWTH/rim-fan/technical.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev A
python development/records/G0-GROWTH/rim-fan/technical.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev B
python development/records/G0-GROWTH/rim-fan/dxf_precision.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev
```

接手先将当前两份真实小样作为回归：A 无几何、级配、分散回退；B 的 G009 必须保持两个 S/至少三个非 S 邻块、合格小板哈希不变；B 输出共享缝按统一精度重建后须 18 个闭合板块和真实漏号拒绝。处理超边数时从生成的真转折和共享缝结构定位，不靠删采样点或放宽计数伪造通过。之后才把生成期邻区约束带入可验证的源码路径，完成正式运行的技术前置。签名、分支最终 SHA 和写入权见 #6 交接。可关闭草稿或回退本批；未改 #25、恢复原包或用户原图。
