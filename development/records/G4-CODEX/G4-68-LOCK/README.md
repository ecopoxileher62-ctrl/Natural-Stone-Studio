# G4-68 锁定与共享边编辑

2026-12-29T18:16:16.6113642+08:00 Codex · Codex Desktop Windows · G4-68-LOCK-20261229 · PR #103 #85 #100 codex/g4-visual-1224 · 右键锁定后重生成本区未锁板弧线、点击处轮廓偏移、拆分与邻板合并。双区撤销重做、保存重开、DXF回读通过。保留节点，非全区重新分块。下一步用含孔洞及不等宽缝样板复测。停止评分，P5取消，性能和G5暂停。 Codex 单写，检查点见本条所在提交。

基线 1e97cacd50548d5cb086fd1a73d12c3029ed9e8b。用户试用的 v0.3.6-trial 未变。本次只提交到 PR 分支。

## 使用与边界

右键锁定一块或多块板，再右键本区石板选择保留锁定板重生成。沿用原风格重新构造共享弧线，整板、相邻板、荒料、面积、节点及接缝校核保留。整区覆盖保护仍有效。此操作保持板数、共享节点和原有拓扑，不能保证每一块都能改形。自由轮廓按点击位置局部偏移，支持反复调整，尚不支持任意手绘闭合线。拆分自动找切线，合并选择最近共享边对侧，可能联动未锁定邻板。无法通过校核则整次回滚。长任务仍可能超时。带孔洞、不等宽缝、任意复杂轮廓尚未覆盖。

## 实测

Windows Python 3.12，Qt offscreen，仓库根目录 PYTHONPATH 包含根、src、application、research/g2_chatgpt 及 development/records 下 G0-LIVE-REGION、G0-FIVE-JUNCTIONS、AB-VISUAL-RESTORE、NSS-NATURAL-SEAM-QUALITY-001。运行本目录 ui.py、reject.py、roundtrip.py A 与 check.py C R1-Pw13。应用回归 python -m pytest -q tests/application -k "not fabrication" -rs，67 通过，1 跳过，14 未选，见 final-tests.log。

- ui.py 用 G4-29-MATRIX/B43.dxf 和 G4-66-FIELD 真实 C 结果，平移复制构造第二个 120㎡ 区，1800×1200、种子43、密拼。载入已有结果，未重跑初始生成。锁 R1-M04，65/143 未锁板变化，锁定板及另一区完整字典相等。见 final.log、result.json、two.dxf、two-out.dxf 和 readback.json。
- 通过工作台异步编辑入口分别验证自由轮廓 R1-Pw79、拆分 R1-Pw13、合回及重生成，每步验证撤销重做、保存重开和两区导出。free-two、split-two、merge-two 的 DXF 和同名 JSON 共 288、289、288 块，重生成 288 块 774 缝。各区围合误差 0 mm²，原有 344 条偏差仍在，非施工放行。全锁四项拒绝见 reject.log。
- A 样板 R1-Sw34 与 R1-Mw200 合并后再拆，204、205 块，见 round.log、merge、resplit。C 先拆再合见 wall.log。早期仅沿原弧线切分失败，后改为校核邻板新弧线及直边接点。first、second、third、fourth、fifth、check、merge、merge2、D、splitA 等日志含试错或中止，非验收。单区试验同名输出以最后一次写入为准。debugrun.py 仅为早期本地诊断。未修改冻结文件或质量门。
