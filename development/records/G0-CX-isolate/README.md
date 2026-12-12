# 单项依赖隔离结果

Codex / Codex Cloud / G0-CX-isolate-20261212，#5 / PR #25。base 54e4495（完整 SHA 见署名）。

保持 G0-CX/requirements.txt 所列其他依赖不变，仅 NumPy 2.5.5→2.2.6，历史 A/B 几何摘要均恢复原断言。numpy22.jsonl 保留全部几何和拓扑，tests.txt 为实际回归结果。Pillow 单独降至11.0.0不改变原失败。NumPy 2.2.6 配 SciPy 1.14.1 的几何另见 numpy22-scipyold.jsonl。

据此将 NumPy 2.2.6 作为恢复候选的推荐审计版本；没有修改产品或期望摘要。尚未定位 NumPy 内部具体行为变化，不推断所有版本范围，G0 与视觉批准不变。

失败尝试同样记录。SciPy 1.14.1 与 NumPy 2.5.5 超出官方兼容范围，scipy.jsonl 仅为诊断，不能用于兼容结论。SciPy 1.18.1 与 NumPy 1.26.4 不兼容，导入 scipy.sparse 抛出 AttributeError，numpy 无 long 属性；compat-newscipy.jsonl 为空文件表示未产生几何，不代表通过。

复现方法在独立候选根运行，使用 G0-CX/requirements.txt 环境并安装下列独立目录。

```bash
python -m pip install --no-deps --target /tmp/nss-numpy22 numpy==2.2.6
PYTHONPATH=.:/tmp/nss-numpy22 python -m pytest -p no:cacheprovider -v tests/test_ab_baseline_regression.py
```

完整交接以 #5 最新评论为准。下一步在上述版本组合下复跑51项重点测试，继续定位 CLI 的已知异常，按总工 G0 审查流程提交。未修改原包，无视觉输出。释放本轮写入权，回滚用新署名更正。
