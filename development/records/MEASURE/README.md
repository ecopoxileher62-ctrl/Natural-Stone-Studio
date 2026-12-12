# 共享矩形测量对照

Codex / Codex Cloud / MEASURE-20261212，#5/#25。单一当前A-r2，6m²矩形seed1022，基线与共享测量各一次25秒上限。compare.py复用CACHE脚本并保存逐块WKB、共享拓扑和完整质量报告；shared_measure.py只在隔离进程替换函数，不修改恢复原包。环境见G0-CX-verified。

基线2.9822秒，共享2.9277秒，均6149次评分，几何摘要完全相同，accepted=false。8项边界/评分一致性测试通过。单次微小耗时差异不足证明有效提速，不据此跑120m²。保留共享测量原型供后续源码集成时参考，当前未将其作为生产性能修复。

报告明确13块中G001/G002有效边不足5且超出分类长度；G008/G009有效宽度不足和长宽比过高；G012/G013长宽比过高。输出为失败样例，未有视觉/使用验收。级配仅warning的旧实现不能替代总纲硬门，仍需后续统一验收。

复跑在准备好的候选根以PYTHONPATH加入NumPy2.2.6目录，执行compare.py baseline与shared，每次timeout25；pytest test_shared.py。逐块几何报告位于baseline-geometry.json和shared-geometry.json。

下一步从已保存WKB提取失败板坐标和邻接，用局部增长/围边失败定点测试判断可行修复；不扫seed、不降低有效边门限。原型可通过不调用apply撤销，原包不变。写入权与远端核验见#5，任务仍未完成。
