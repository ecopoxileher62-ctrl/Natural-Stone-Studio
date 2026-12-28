# G4-56 项目迁移、导入诊断与换图保护

Codex / Codex Desktop Windows / G4-56-TRANSFER-20261228 / PR #103 / #85 #100。基线 815a701cde91d3af5b6c310fcd84ff6a6d35da58。本轮优先完整性和适应性，复用小样，不重复生成或调参。未动质量门、性能和 G5，未发包。

- 顶部「迁移副本」将当前内存中的项目写入暂存区，重新解包核对资产、CAD、图层、设置、历史版本、批次、自定义图和方案引用，成功后才替换目标文件，不重定向当前工作文件。常规打开也检查引用。内置风格仍依赖同版本软件自带登记原图。只需复制 nssproj；无需另带 CAD、图片、临时计算目录或本机最近项目记录。
- 轮廓断口和分叉显示总数、前 3 处位置、图层和实体句柄，自交显示对应实体及可用交点。提示可选中复制。未改变连接容差及拒绝规则。
- 相同 CAD 与选层重复导入保留版本。已有图纸时，新图先通过检查，再保存旧项目并新建独立项目，只继承共用参数、单套方案及对应自定义图。待生成参数不会进入当前主版的导出，导出前与现有偏差提示合并说明。
- 验证为同一台 Windows 上的独立 Qt 进程，非两台物理电脑。flow.py 从上轮图层、图块、历史多版三份项目生成副本。原项目改名后，子进程在新用户工作路径、仅有一个项目文件的目录打开，比较资产与工作区哈希。两区带孔项目保留选层，旋转块项目保留 25 面 51 缝，多版项目保留 4 版、3 套方案和 1 张自定义图，可恢复历史。两份已有结果重新导出，25 面及 127 面，回读围合差均在原 1e-5 mm² 门内。图块仍有 21 处偏差及面积比例提示，多版所选版本仍有 112 处偏差，均仅供设计核对。图层项目只有边界，未重复生成。断口和自交拒绝，换入凸度图后原工程独立保留。
- flow.log、checksums.json、desktop.png、三份 nssproj 及两份 DXF 在本目录。按 G4-55 的项目 Python 路径、QT_QPA_PLATFORM=offscreen，从仓库根执行 flow.py。tests.log 覆盖 tests/application 的 test_migration、test_project_recovery、test_contours、test_preset_library、test_controls_link、test_region_manager、test_ui02、test_paving_controls、test_curved_export、test_cad、test_default_stock_size、test_project、test_import88 及 research/g2_chatgpt/test_multi_outer_source.py，59 passed，6 subtests passed。

下一步优先验证独立安装环境和不同 Windows 用户路径的迁移兼容性，再检查混合图层诊断和整套操作。Codex 单写至同步，接手核对 PR 头。
