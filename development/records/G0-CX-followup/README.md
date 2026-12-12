# 依赖兼容性追加审计

Codex / Codex Cloud / G0-CX-followup-20261212，#5、PR #25，base c221a683f448d25563408a4cf07c19d4159be87c。

用户委托由开发端判断技术推进顺序，用户负责视觉验收。技术决定由开发端提出并按仓库关卡记录。本轮优先追查历史 A 摘要失败。

隔离虚拟环境将 NumPy 改为 1.26.4、SciPy 1.14.1、Pillow 11.0.0。初次安装提示 OpenCV 5.1 要求 NumPy≥2，改用 OpenCV headless 4.10.0.84 后 pip check 通过。完整版本见 requirements.txt。

执行候选 tests/test_ab_baseline_regression.py，2 FAIL，历史 A 和 B 均失败。fixture.py 输出保留 geometry.jsonl，未使用历史图片进行视觉验收。本次同时改变多个依赖，仅能排除这个完整组合，不能定位到单个依赖。原因仍未定位，产品未修复，G0 未放行。

复跑时隔离解包 recovery 原包，安装本目录 requirements.txt，在候选根运行 python -m pytest -p no:cacheprovider -v tests/test_ab_baseline_regression.py，并以 PYTHONPATH=. 运行 ../G0-CX/fixture.py。下一步检查包内测试期望对应的原始环境或历史清单中生成器改动，保持失败断言。

全部成果在本目录，最终提交和远端核验见 #5 评论。释放本轮写入权。回滚通过新署名 PR，保留原包。
