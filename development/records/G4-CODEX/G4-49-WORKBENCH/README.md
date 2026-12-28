# G4-49 工作台批量区域与版本管理

Codex / Codex Desktop Windows / G4-49-WORKBENCH-20261228 / PR #103 / #85 #100。基线 6363572063db5b07c389d0d3edb24353b3c5dda2。用户要求优先完成整套功能，暂停按区调参、性能和 G5。本次未改引擎和验收门。

在工作台导入 DXF，点击区域管理。双击行定位，勾选后可套用当前参数、恢复共用、生成选区，或直接补齐所有空白区。共用参数修改保留已有独立设置。参数变更生成后生效。整批成功才产生新版本。可命名主版并选对比版，重新打开项目恢复选择。导出使用主版。

## Windows 实测

从仓库根目录运行，使用项目 Python 环境，PYTHONPATH 含仓库根、src、application 及原引擎路径，QT_QPA_PLATFORM=offscreen。对话框输入和设计导出提示用自动化应答。截图来自真实工作台。

- run.py 与 run.log 使用 application/fixtures/two_small_regions.dxf，A，1500×1000。依次生成一区、补齐二区、批量重生成两区。补齐保留一区完整数据，30 块，4 处分缝偏差。第三版 30 块，0 处偏差。重新打开 design.nssproj 恢复第二版主版和第三版对比，plan.dxf 回读通过。runs 保存生成证据。第三版交点优化等待较长。
- cancel.py 与 cancel.log 使用上述项目验证运行中取消，版本数和几何保持，按钮恢复。实测于第二版保存后独立运行。
- nanjing.py 与 nanjing.log 复用 G4-48-NJ/full 的 25 份 layout.json 和南京原图，未重新生成。1800×1200，1074 块，项目重开数据相等，勾选 3、6、25 并定位 25。nj.dxf 图层、编号、围合回读通过。此处 full 原始记录有 654 处偏差，区别于前轮局部调整后的 652。1 区比例未达标。所有导出仅供设计核对。
- tests.log 记录 tests/application 下 test_region_manager、test_ui02、test_paving_controls、test_curved_export、test_cad、test_default_stock_size、test_project、test_import88 共 27 passed，另 6 个子测试通过。dialog-failure.log 与 locate-failure.log 分别记录首次对话框方法重名及隐藏画布未初始化，均已修复。

下一步用南京项目验证批量套用不同接缝方案后生成选区、撤销、重开及未选区域数据比对。无施工放行，不发包。Codex 单写，接手前核对远端 PR 头。
