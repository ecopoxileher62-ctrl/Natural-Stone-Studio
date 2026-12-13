# G0 历史 A/B 归档几何回归

Codex / Codex Desktop Windows / G0-FIXTURE-01a26cea · 2026-12-13（北京时间）。Refs #6、#5、#1。基线 `86e864eda64fd765a38d843c4270f854a4cf9d0e`，分支 `codex/g0-fixture-validation`。候选 SHA、PR、合并及写入权状态见 #6 交接评论。

旧 Windows 比较脚本按文件行和共有石块配对。用现有夹具删去 B 行和 A 的 G001，旧脚本仍退出 0，只生成一条 13/14 块报告。新比较固定两种历史样例，按风格和完整 ID 匹配；逐点检查石块外环与内环、边界、共享缝，逐项对比用缝方向、石材关联、种子、原图身份、违规标记和闭合检查输出。输出坐标差按每轴最大绝对差计算。此专用夹具要求顶点顺序一致，换序会报警待复核。`1e-5 mm` 仅用于这组归档数值对比。

| 已退役基准 | 石块 | 共享缝 | 石块和缝的最大坐标差 |
|---|---:|---:|---:|
| 历史 A，seed 1022 | 14 | 51 | 0.000002482 mm |
| 历史 B，seed 1021 | 12 | 45 | 约 9.09 × 10⁻¹³ mm |

两组的边界坐标、拓扑关联、违规标记及闭合检查输出一致，均通过本次归档比对。两组 WKB 摘要不同，并且解码后确有小幅坐标差。原执行环境的 Shapely 和 GEOS 均不同，具体引入坐标差的依赖或算法步骤未隔离。原有违规仍可复现。现用 A-r2/B-r2 的路由、120 m² 正式样板和产品硬门仍待核验。

## 复现及交接

从仓库根运行。使用 Python 3.12、Shapely 2.1.2 和 NumPy 2.3.5（此次比较环境）。`base.jsonl` 的原字节来自现有 [#25 归档提交](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/tree/30c828975d58f84c99d77e3c45c385c989d7ae58/development/records/G0-CX)，先 fetch `codex/g0-086-audit` 使提交在本地可读。

```text
python -c "from pathlib import Path; from subprocess import check_output; Path('base.jsonl').write_bytes(check_output(['git','show','30c828975d58f84c99d77e3c45c385c989d7ae58:development/records/G0-CX/base.jsonl']))"
python development/records/G0-FIXTURE/compare_fixtures.py base.jsonl development/records/WIN-RUN/fixture-output.jsonl
python -m unittest discover -s development/records/G0-FIXTURE -v
```

退出码为 0（比较通过）、1（记录有差异）或 2（夹具输入无效）。输入 SHA-256、旧比较漏报复现及 9 项测试结果见 [validation.txt](validation.txt)，当次完全结果见 [archived-comparison.json](archived-comparison.json)。本批没有重跑生成器或改写历史证据。下一端可直接对候选构建产生的同格式夹具运行此比较，再独立处理现用参考图路径和构建缺口。#25 的写入权仍归原负责人。G0 依然待核验。若需回滚，revert 本批 PR 即可。
