# G4-85 双孔边界转角
2026-12-31T16:41:48.2380697+08:00 Codex · Codex Desktop Windows · G4-85-CONTACT-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · P1 固定 CAD 跨段转角，双孔 B 小档面积达标，E 标准仍未达标，两个 DXF 回读围合覆盖误差为零。 Codex 单写，检查点为本条所在提交。

基线 5d2e79d7626ba47d19844cb3741dc552899137b8。G4-84 首次推送连接失败后已重试并核实远端。replay.py E before 在该基线复现 Source curve gap，见 before.log。节点 27 沿第 9 段从 1 移至 0.21861，同一参数被写到第 10 段。planar_joint.py 和 stone_limit_worker.py 在桌面参考布局的常规及 B 补充搜索前固定跨段连接，保留同段双边接触点移动。未改冻结文件或门限。

沿用 G4-84-REGIONS/holes.dxf，1800×1200，种子 43。运行 python matrix.py fixed 1 和 python matrix.py alternate 4。fixed/1 及 alternate/4 下有实际几何、报告、out.dxf 和 audit.json。
- B 偏小 53 块，P/M/S 面积 34.63% / 53.74% / 11.63%，local_pass 真，偏差 10 至 8。
- E 标准 41 块，调整稿面积达标但第 11 板未通过，未采用。保留原布局，local_pass 真，面积 26.15% / 65.26% / 8.59%，偏差仍 27。两图各保留 2 孔。非施工放行。
- python -m pytest tests/application -k "not fabrication" -q -rs 通过 95 项和 6 子测试，1 跳过，14 排除。含 test_boundary_plan.py。仅重跑上述两项实生成，未将上一批另 13 项计为本提交回归。
- 下一步用 matrix.py check 0 2 7 跨形状核验转角固定，关注有效边及面积同时达标。未发包，不做评分，P5 取消，性能及 G5 暂停。
