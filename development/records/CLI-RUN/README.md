# 当前A完整CLI诊断

Codex / Codex Cloud / CLI-RUN-20261212，#5 / PR #25。整合origin/main的技术自治和用户使用验收规则，冲突日志均保留。

实验假设为显式检查参数修复后的候选可跑通当前A-r2。只用仓库当前A原始图，单个120m²矩形（12000×10000mm）、seed1022，60秒上限。运行隔离修复候选，NumPy2.2.6环境，其余版本见G0-CX-verified/requirements.txt。选择--approve-reference仅为开发端允许已获准原图的诊断运行，不代表档案、视觉或产品批准。完整调用如下，在修复候选根执行。

```bash
PYTHONPATH=.:/path/to/numpy22 timeout 60 python -m natural_stone_studio generate boundary.dxf output-A --image /repo/references/originals/A/REF-A-original.webp --seed 1022 --approve-reference
```

boundary.dxf保存输入；exit.txt为实际退出码（124表示到达时间上限），run.txt为stdout/stderr。output-A如有文件均保留，空目录不构成成功。治理回归22项通过。未运行B–E或GUI，未取得视觉和使用验收。失败停止，不增加seed。下一步依据exit与堆栈定位自定义参考生成路径的性能/失败位置，先最小复现再决定后续实验。远端与释放写入权见#5。回滚通过新PR，不改恢复原包。

实际结果退出码 124，本轮未完成生成，不能提交视觉验收。
