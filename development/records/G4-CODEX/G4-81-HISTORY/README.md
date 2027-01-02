# G4-81 多步组合及版本恢复
2026-12-31T10:29:22.8832602+08:00 Codex · Codex Desktop Windows · G4-81-HISTORY-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · 多步退回、重做、回到编辑前，连续拆分重合，选区内指定合并及历史恢复。应用 91 通过，五组 DXF 围合及覆盖误差为零。 Codex 单写，检查点为本条所在提交。

基线 67545b4c47eb58e061fac881b3c43c74e7af8338。承接 G4-80 的单次重合限制及用户多步编辑要求。board_edit.py 按后进先出保留连续画线拆分局部记录，重开可逐次重合。其他改形后使用已保存的历史版本。workbench.py 的多选几何编辑支持保留步骤后退回、重做、回到编辑前，在退回后保留新操作会清除原重做分支。合并可指定子集。历史恢复选择同图纸保存版本，预览并确认新版本，保留当前锁定状态和其他区域。要求相同生成请求、边界和未选板数据，不自动拼接同一区域的两套不同拓扑。编辑窗口的临时步骤在确认前不持久化。

## 验证和交接
Windows Qt offscreen，仓库根目录、application、src、research/g2_chatgpt 加入 PYTHONPATH。运行 python development/records/G4-CODEX/G4-81-HISTORY/ui.py。final-ui.log 是最终实测，ui.log 为早期双孔测试。直接驱动桌面对话框、选择处理、后台校核及项目服务。未用鼠标逐项点击菜单，未构建试用包。复用真实布局，未重新生成。PNG、DXF、回读 JSON 同名。五次提交均检查未选面和锁定列表、撤销重做、保存重开及 DXF 回读。
- G4-70-BLANK/bridge-43.json 配 G4-78-SHAPE/cuts.json。double 双孔连续两刀 113 块，测试回到编辑前和重做。twice 重开后逐刀重合 111 块，history 从拆分版直接恢复 111 块。原环逐板一致，36 条原有告警。
- G4-79-RIM/variable.json 配 B43.dxf。subset 选四合三，排除板及其余板不变，203 块。unmerge 历史恢复 205 块，原环逐板一致，155 条告警。围合通过不等于施工放行。
- python -m pytest tests/application -k "not fabrication" -q -rs，tests.log 记录 91 passed、6 子测试、1 跳过真实生成、14 排除。test_selection_geometry.py 覆盖漏选和锁定冲突拒绝。
- 下一步先用 ui.py 复现，再验证不同区域独立编辑后的跨版组合及冲突提示。P5 取消，性能、G5 暂停，不做评分。
