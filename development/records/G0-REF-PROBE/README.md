# 现用 A/B 原图解析核验

Codex / Codex Desktop Windows / G0-REF-PROBE-01a26cea，2026-12-13。Refs #6 #5 #19 #21。基线 `f7f5da0dcd2b258e0b1c87d4f5f9aae56788b142`，分支 `codex/g0-current-reference-probe`。

恢复包校验并隔离解包后，用现用 A-r2、B-r2 原字节各跑一次自动识别和显式线稿分析。四次均在每次 15 秒的上限内完成，原图与输出档案的 SHA-256 均匹配锁。四次均选中暗缝 Otsu 线稿算法，并保留待人工复核状态。

| 原图 | 两种模式检测到的组件 | 触边截断 | 分割置信指标 |
|---|---:|---:|---:|
| A-r2 | 89 | 0 | 0.7500 |
| B-r2 | 27 | 1 | 0.7268 |

检测数量只是分割器输出，尚未逐块验证。旧版内置 A/B SHA-256 白名单仍绑定退役原图，现用两图可由分析器解析，但源码里的内置冻结生成路由不匹配。后续可复用此次绑定当前 SHA 的档案做隔离诊断，先验证轮廓和邻接，再核验现用参考图的生成路径；不得继承旧档案或清除人工检查标记。未运行生成器、未产出 120 m² 样板，G0 仍待核验。

## 复现与接续

Python 3.12.16 / NumPy 2.3.5 / Shapely 2.1.2 / opencv-python-headless 5.1.0.95。以下命令在仓库根运行，使用新的临时解包目录。

```text
python tools/verify_recovery.py --extract ../nss-reference-audit
python development/records/G0-REF-PROBE/probe.py ../nss-reference-audit/NaturalStoneStudio-0.8.6-dev result.json
```

[实际结果与档案](result.json)包含形态分布、方向、邻接、哈希和审核状态。新端先查看 #6 的 PR、候选 SHA 和写入权状态，再按上述方式复核或继续 #5 的实际生成诊断。撤销本批可关闭草稿或在合入后 revert。没有改动恢复包、原图或 #25。
