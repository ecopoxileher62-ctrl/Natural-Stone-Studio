# G4-73 整图管理及画布批量操作
2026-12-30T11:33:51.3272341+08:00 Codex · Codex Desktop Windows · G4-73-PLANS-20261230 · PR #103 #85 #100 codex/g4-visual-1224 · 整图方案保存切换、双版联动及分区组合、框选区域与批量锁定解锁。双区223板4孔DXF围合误差均0，应用回归75通过。 Codex 单写，检查点为本条所在提交。

基线 21b2393e938172f58f11f9b721424b6af0977715。为减少手工逐区恢复，修改 workbench.py，在同一工程当前 CAD 中保存整图版本与参数（包括待生成参数），按区组合沿用实际生成参数。Ctrl 拖框选区，编辑模式按编号位置批量锁定或解锁。版本组合保护主版锁定板。

本目录 ui.py 在 Windows Qt offscreen 下以 G4-70 bridge 和 G4-71 ui-44 已生成结果联调，平移复制第二区，3–8 mm 不等缝。见 ui.log、plans.png、pair.png、two.dxf、two-out.dxf、two-report.json。切换、组合、撤销重做、联动缩放、框选、锁定冲突、重开和切回备选导出通过。初次模拟菜单卡住，改为定时键盘操作，修正测试字体初始化缩进后复跑通过。
python -m pytest tests/application -k "not fabrication" -q -rs 结果见 tests.log，75通过，1跳过真实生成，14排除，6子测试通过。未重新生成、未实机交互验收。未改质量门。P5取消，性能和G5暂停，未发包。

下一步在普通 Windows 桌面打开多区域项目，复核不同显示缩放下的双画布平移及批量参数编辑流程。
