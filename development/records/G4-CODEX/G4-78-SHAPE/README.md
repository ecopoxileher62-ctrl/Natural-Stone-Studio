# G4-78 多选几何编辑及交接
2026-12-31T02:40:35.5414106+08:00 Codex · Codex Desktop Windows · G4-78-SHAPE-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · 多选编辑新增轮廓控制点、直边收口、多缝联动、相邻板组合合并、多步拆分及回退。86 通过，五组 DXF 围合和覆盖误差均为零。不等宽缝合并仍有限制。 Codex 单写，检查点为本条所在提交。

基线 f8b0b0dbe87a46c6c7f4313262f43b6366272169。根据用户 P1 反馈，workbench.py 接入预览和多步事务，selection_geometry.py 计算控制点及拖动，board_edit.py 校核整组选区并保留未选板。菜单从编辑石板进入多选。控制点取曲线内部至多三处，批量作用于选区内有标记的共享曲线。收口限沿连续直边，不能越过转角或改动 CAD。先保留本步再切换工具，确认写入一个版本，取消丢弃全部，撤销恢复原版。

## 实测
Windows Qt offscreen，仓库根目录及 application、src、research/g2_chatgpt 加入 PYTHONPATH。python -m pytest tests/application -k "not fabrication" -q -rs 见 tests.log，86 passed、6 subtests、1 跳过真实生成、14 排除。python development/records/G4-CODEX/G4-78-SHAPE/ui.py 直接驱动对话框及后台校核，复用真实布局，无重新生成。ui.log、同名 PNG、DXF、JSON 可查。逐字典核对未选板含锁定板，撤销重做、保存重开、DXF 回读。control 另测退步和取消。
- G4-70-BLANK/bridge-43.json 与 bridge.dxf 双孔洞不等宽缝，control、rim、seams 各 111 块，double 连续两刀后 113 块，均有 36 处分缝告警。
- G4-66-FIELD/field/A-1-1800-standard/1/layout.json 配 G4-29-MATRIX/B43.dxf，merge3 密拼三合一后 203 块，154 处分缝告警。围合通过不代表施工验收。
- probe、merge_probe、split_probe 及对应日志记录选例。双孔洞部分合并涉及不同外侧缝宽或整板不合格，被拒绝。rejoin.py 首刀后重合触发整板校核，见 rejoin.log。下一步先运行该脚本分辨有效边、荒料和板形原因，保留全部质量门。曲边滑动及不等宽缝成功合并未验证。P5 取消，性能和 G5 暂停，未发包。
