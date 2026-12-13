# 预留分散小板与级配复核

Codex / Codex Desktop Windows / G0-RESERVE-01a26cea，2026-12-13 北京时间。Refs #5、#6、#38。分支 `codex/g0-current-growth-audit`，本批基线 `92a0ba204e2ea12ad51d0177795f61dc1af8b669`。复用固定 A/B 6 m² 失败小样的实际石材数据、已验证拓扑和锁定参考来源。试验在隔离的区域候选阶段先预留完整 S 多边形，再分配同一区域的余面；不改石材级别标签、不覆盖恢复包、产品源码、现用原图或 #25。此机制尚未接入铺装主流程，也没有重新运行铺装生成器。

## 最终实测

| 固定小样 | P 面积 | M 面积 | S 面积 | 现有几何硬错 / 四岔 | 小板聚集 |
|---|---:|---:|---:|---|---|
| A，预留三块新 S | 38.69% | 51.31% | 10.0015% | 0 / 0 | 无 |
| B，预留两块新 S | 33.52% | 54.44% | 12.04% | 0 / 0 | G009 |

A 的实际 S 面积只高出 10% 下限约 90 mm²，不能据此承诺跨边界或种子稳定。两图的共享缝在独立复核时从真实多边形重新构建；空洞、重叠及闭合错误均为零。B 的 G006、G008、G009、G012、RESTORED-S 五块原合格小板的 WKB 均与基线完全一致，且新小板未增加聚集名单。B 仍有计数级配警告；总纲比例按面积核查。

## 做过什么，以及为何停止

1. **起始对照。** A 的角落裁切 22 个候选均未得到一块合格 S 和一块合格余板。B 从 G004 单板 9 个切分也未得到两块合格非 S，因此第一批没有进入 B 小板预留。这些零结果以原始 JSON 和退出码保留。
2. **沿现有连续边预留。** B 一次预留两块 S，把中板占比从 58.18% 降到 54.44%，S 从 8.30% 升到 12.04%。A 的 20 个初版候选中 19 块预留轮廓实测归 M（主要长度约 507.9 mm，超过当前候选 S 上限），同时有 8 个余板长宽比超限。以同面积将底边从 335 加宽到 375 mm，缩短向内深度后，A 三次选择新小板成功，P 从 44.29% 降为 38.69%。未改成品约束或评分门槛。
3. **B 聚集仍未解。** G009 邻块明确为 G004/M、G006/S、G011/P、G012/S，两块小板占四个邻块的 50%。进一步对 G004/G002 与 G004/G005 的联合区域做 18 个直线切法，均未得到双合格；复用旧接缝延长的 6 个切法，要么拆不成两个连通区域，要么余板长宽比超限。最后在真实 G004/G011/G009 三岔尝试 6 个固定中板预留构造，亦全因原有板剩余不合格而拒绝。保持已通过面积比例的 B 样例，停止这些局部切线方法。没有放宽 G009 的判定或修改已有小板轮廓。

## 复现与接续

依赖沿用 [G0-GROWTH](../README.md) 的 Windows、Python 3.12.16、NumPy 2.2.6、Shapely 2.1.2 和 GEOS。输入均来自同分支已存、经校验的 0.8.6 归档试验。以下从仓库根运行，路径指向用 `tools/verify_recovery.py --extract` 得到的只读解包。G009 诊断按 #6 公布的最多候选、全场审查次数及时间上限执行。

```text
python development/records/G0-GROWTH/reserve/allocate.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev B separate
python development/records/G0-GROWTH/reserve/allocate.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev A reserve
python development/records/G0-GROWTH/reserve/allocate.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev B reserve
python development/records/G0-GROWTH/reserve/allocate.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev B separate-union
python development/records/G0-GROWTH/reserve/allocate.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev A edge
python development/records/G0-GROWTH/reserve/allocate.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev B edge
python development/records/G0-GROWTH/reserve/followup.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev A
python development/records/G0-GROWTH/reserve/followup.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev B
python development/records/G0-GROWTH/reserve/allocate.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev A edge-wide
python development/records/G0-GROWTH/reserve/junction.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev
python development/records/G0-GROWTH/reserve/verify.py ../nss-growth-audit/NaturalStoneStudio-0.8.6-dev
```

[最终独立核验](verification.json) · [A 候选实际几何](A-edge-wide-geometry.json) · [B 候选实际几何](B-edge-geometry.json) · [A 预留失败量测](A-edge-failure-detail.json) · [B 三岔失败](B-junction.json)。SVG 仅为真实算法诊断输出。

下一端保留 B 五块小板，以 A 预留成功及 B 预留两板成功为生成接口回归，把 B G009 周围至少一个非 S 邻块从生成阶段留成更宽的预分区，再在全局分配时校验小板接邻。不要从这两份已裁定失败的局部切法扩参数。A 小样满足本批几何、面积与分散检查；B 小板聚集仍失败，主引擎集成、完整技术门和正式 120 m² 未放行。候选 SHA、仓库验证和写入权见 #6 交接，撤回可关闭草稿或回退本批提交。
