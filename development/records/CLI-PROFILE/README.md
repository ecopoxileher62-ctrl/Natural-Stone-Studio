# 有界调用诊断

Codex / Codex Cloud / CLI-PROFILE-20261212，#5/#25。当前A-r2、120m²、seed1022。首轮cProfile+faulthandler每5秒采样，计划25秒停止，实际进程139原生崩溃，仅有不完整run.txt，无有效pstats；崩溃原因未定位，不推断为产品本身崩溃。

第二轮移除信号栈采样，以Python调用事件计数，15秒停止、外层25秒上限。safe_profile.py、safe.txt、calls.json可复现。成功保存调用栈，位于global_graph_generator.generate_global_graph:600→_shape_score:232→semantic_geometry.substantial_notch_count:195。仍在首个候选布局增长阶段，未到CLI检查/导出。调用次数不是耗时占比，不宣称已定位唯一热点。

架构检查表明参考形态启用area_grading时_scaffold spacing被压到145mm，120m²产生大量三角网格；局部增长对相邻合并反复计算形态与语义边。证据支持下一步定点计时/重复几何缓存验证，不支持降低质量门或替换当前原图。下一实验应固定一小边界、相同种子，最多基线/缓存两次，比较几何与检查完全一致后才正式120m²。

未完成生成、未有视觉/使用通过，无需用户验收本轮诊断。全部证据本目录；当前图和输入复用CLI-RUN。下一端从safe_profile复现，写入权与远端SHA见#5。无额外费用服务，平台用量未提供。
