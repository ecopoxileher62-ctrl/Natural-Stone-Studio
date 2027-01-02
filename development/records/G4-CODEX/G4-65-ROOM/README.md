# G4-65 大面积初始分区

Codex · Codex Desktop Windows · G4-65-ROOM-20261229 · PR #103 · #100 #85 · codex/g4-visual-1224 · 基线 659091248bdc603fcd8d970bcf6aa44dfc7dae5e

[最终采用图](compare.png) · [前后统计](results.json) · [回归](regression.log) · [DXF](export.log)

沿用 G4-64 环境。G4-29-MATRIX/B43.dxf，120㎡，1800×1200，种子43，标准档密拼。空目录依次运行 run.py field ABCDE 2、compare.py、export.py。compare.py 校验 C 轮廓、分缝与 G4-64 完全一致。未采用的试排图单独标注 rejected，按 mix-refit/geometry.json 实际边绘制，不作施工依据。

reference_arc_layout 将已有 B 试排参数化。reference_partition 为 ABDE 的初始候选按长弦顺序试排登记风格弧线，按两侧整板已接纳的弧线同时重建，取双计数较严者距上限 8 的余量。饱和板和余量不足的供板不交换目标。layout_mix 为 ADE 同种子同板数布局增加初版实际整板反馈，集中调整近等大聚集处。试排是规划估计，不能保证后续选弧可行。保留全部生产校核和原布局回退。额外试排有耗时。未改冻结文件，不逐条修缝，性能优化、G5、发布暂停。

## 过程与失败

- field.log 首次 B 进程载入了误改的 B 专用函数，style 未定义。已恢复 B 专用规则，见 failed-B-import 和修后 B.log。首轮测试加载顺序导致7项错误，按仓库流程先载入 curve_trial 后复测。警告来自既有二维 np.cross。
- first 和 second 为 ADE 试验。第一版全场附加弧线约束，第二版恢复原有分风格约束并允许整份目标互换。两版均未满足替换条件。过程补丁相对基线，包含各阶段测试。
- measured 加入实际整板反馈。D 评分停在第 1 轮 48/499 超过 100 秒，人工终止本次测试进程树，根因未定位。E 的邻板中位比偏离目标，恢复后段邻板对比约束。见 final.log。以 field 中最终文件为准，mix.json 记录候选和采用判定。

2026-12-29T09:56:27.5524256+08:00 Codex / Codex Desktop Windows / G4-65-ROOM-20261229 · PR #103 #100 codex/g4-visual-1224 · P1 120㎡五组均通过生成与面积，DXF围合差0。E新布局近等大24.10%至23.75%，邻板比1.6626至1.7026，余量7.48至6.19毫米，偏差201至187。A/B/D候选偏差184/146/192，未替换。C逐项一致。50测试28子项通过，10883警告。D评分停滞重跑成功但根因未明。下一步核查分区调整后全场共享弧线变化，未施工放行，性能及G5暂停。 Codex 单写至同步。
