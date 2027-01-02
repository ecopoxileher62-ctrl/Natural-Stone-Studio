# G4-63 三档尺度与相邻板穿插

Codex · Codex Desktop Windows · G4-63-MIX-20261229 · PR #103 · #100 #85 · codex/g4-visual-1224 · 基线 b20f3ad782f01041171b23d079714146da95cf4d

上轮南京 C 1800 偏大档因荒料校核恢复到 12 块，与标准档相同。planar_worker 在通过面积分级的原图布局上，按 layout_mix 的档位差、实测余量及 G0 邻板面积比偏差决定是否再求解一次。保留同一种子及 CAD，块数建议受边界下限限制。reference_partition 对共享边两侧交换原有面积目标，planar_speed 加强最大板最佳旋转方向的接触目标。全部沿用注册图、原分级及整板校核。小样按整板分级，大图保留连续面积求解。候选须通过原几何与面积门，偏差数、余量、近等大相邻比例、邻板中位比距原图的误差任何一项升高均不替换。多一次求解会增加部分任务用时。未逐条修缝，性能、G5、发包暂停。

## 复现

沿用 G4-62 的 Python 环境和路径，固定种子 43。空输出目录中运行 run.py grid CABDE 4、run.py field ABCDE 3、report.py 和 export.py。grid 为南京第 8 区两种荒料三档，field 为 G4-29-MATRIX/B43.dxf 的 120㎡，1800×1200 标准档。field-discrete-A 和 field-discrete-E 留存早期按整板分级的未采纳试验，连续求解重跑记录为 continuous.log。其他路径未变。mix.json 记录候选选择，失败见对应试验的 report.json 或 failure.txt。以 matrix.md、results.json 和各区实际 layout.json 为准。近等大比例只反映局部均质程度，不能证明蜂窝感消除。DXF 围合与施工放行为独立结论。

2026-12-29T09:29:22.0937552+08:00 Codex / Codex Desktop Windows / G4-63-MIX-20261229 · PR #103 #100 codex/g4-visual-1224 · P1 南京8区30组生成与面积均通过，10组档位块数均严格递减。A1800偏小、C1800偏大改善，余下28组及120㎡五张大图几何与G4-62一致，五份DXF围合差0，未施工放行。A大图新候选偏差155增至187被拒，下一步从初始邻板目标与弧线可行性联合布局改善大图。45项测试及28子项通过，73警告。G5及性能暂停，无发包。 Codex 单写至同步。
