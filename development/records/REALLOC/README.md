# 既有重分配器复用诊断

Codex / Codex Cloud / REALLOC-20261212，#5/#25。固定LOCAL已保存12块失败布局，一次迭代、merge8/split4/group2候选、30秒上限，visual_guard=True。使用恢复候选已有optimize_reallocation_iterative和_rebuild，归档1800×1200、最小宽200仅用于算法诊断，不构成用户或厂家输入的加工可行性批准。

实际0.185秒，两个候选，eligible0，rejected_non_improving2，no_strict_improvement停止，steps0。前后硬门计数完全一致，四岔0、拓扑0，但尺寸3、长宽比5、少边1。未提交任何修改。全部前后石块/拓扑/审核/候选计数见result.json，geometry.json另存WKB。脚本run.py在准备候选根运行，环境G0-CX-verified。

运行出现detail_stone_review.chain_penalty方向归一化RuntimeWarning，原文run.txt保留，原因尚未定位，不能假称该评分稳定。没有候选通过，不关闭质量问题。当前局部修补方向连续无完整通过证据，不继续加候选或重复试参。下一步转向生成期：从MEASURE原布局识别极窄围边形成的增长/余留面分配节点，针对生成期约束写定点回归；该方向优先于扩大后处理搜索。

用户未验收，正式120m²与完整软件仍未通过。原包和LOCAL均未覆盖。远端提交/写入权释放见#5。若接手先读取本目录result.json的diagnostics和initial_audit，再检查生成器残余面分配，避免重跑本次搜索。
