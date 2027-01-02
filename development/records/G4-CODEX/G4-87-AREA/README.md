# G4-87 荒料约束下的面积分配
2026-12-31T18:25:38.4950864+08:00 Codex · Codex Desktop Windows · G4-87-AREA-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · P1 荒料约束下的面积分配，15/15 几何、面积与 DXF 通过，BCDE 和 A 标准几何保持。 Codex 单写，检查点为本条所在提交。

基线 89067e8034978da34335cca492d40f01f4e16951。PR #103 仅对参考排板 A 非标准档、非锥形的复杂或多区域面积失配启用。planar_worker.py 以扣除最大板后的平均面积计算可调整块数，保留偏小高于标准、偏大低于标准及边界最低块数。块数无调整空间时允许同段接触点参与，固定跨段转角。reference_partition.py 在复核布局中启用已有同向长宽荒料约束。必须同时通过原几何和分布检查才替换。没有修改评分、质量门、种子恢复次数或冻结文件。
- 13 组种子 43，B 与 C 偏大恢复至 44。A 偏小双孔小板面积 24.52% 降至 12.63%，67 至 60 块，偏大狭长大板 51.11% 降至 36.59%，保持 17 块。告警分别 9 至 12、1 至 5。其余 13 组 faces、seams、origin、wall_spans 完全一致。见 comparison.json。回归 101 通过、6 子测试通过、1 跳过、14 排除。
- 环境同 G4-86，仓库根、application、src、research/g2_chatgpt 加入 PYTHONPATH，OPENBLAS_NUM_THREADS=1。复制本目录脚本和三张输入及 partial/pair.dxf 到同级空目录。python matrix.py 11 12 4 1 8 14 2 3 6 7 9 13 0 5 10，python summary.py，python compare.py，python partial.py。原始请求和 G4-86 一致。保留 runs 各组布局、实测、DXF 及回读。BCDE 测试与 A 修改并行，BCDE 分支未变。非全因子，未放行施工。
- count-only-10 与 free-10 均因标准档仅多一块而无可调块数，预留荒料后大板仍占 44.21%。residual-10 在非矩形域额外按固定分档反馈后大板仍占 50.70%，已撤回。stock-5 是荒料约束初测，runs/5 复测最终代码。
- 双区域重新生成第一区 C 标准换 A 偏小，13 至 30 块，另一区 20 块哈希不变，前后整图 DXF 围合及覆盖误差均为 0。见 partial/audit.json。
- python -m pytest tests/application research/g2_chatgpt/test_layout_recovery.py -k "not fabrication" -q -rs，结果见 tests.log。下一步以其他复杂边界对比可切性、面积和告警的共同变化，不逐缝调整。P5 取消，G5 和性能暂停，未发包。
