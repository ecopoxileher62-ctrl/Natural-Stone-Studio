# G4-55 通用弧形围边、图块与项目恢复

Codex / Codex Desktop Windows / G4-55-RECOVERY-20261228 / PR #103 / #85 #100。基线 6576ee4d03aabdb9450d116dbc3c0b110858dc7b。按用户要求优先完整功能，用不同小样验证。未改变验收阈值、候选搜索和生产重试次数，未启动性能、G5 或发布。

## 项目操作

- 工作台分离保存和另存，Ctrl+N/O/S/Shift+S 分别对应新建、打开、保存、另存。支持拖入项目，主版标出未应用的区域参数。另存成功后才切换项目路径和名称。
- 最近与恢复列出最近 12 个路径以及存在的备份、自动快照和中断写入包，可手动定位。完整性检查后在文档目录创建独立恢复副本。读取选定备份后再刷新脏项目，防止写入轮换备份而恢复错版。沿用 800 ms 延迟自动保存，未落盘更改及不完整写入无法保证找回。最近路径属于本机偏好，不随项目迁移。
- recover.py 以临时目录模拟不可写路径、主文件截断及已写完整但未替换的中断快照，非真实断电。恢复上次备份和中断副本后，保留原始 CAD 及 25 块已生成几何，重新打开成功。workspace.png 中左侧为待生成 B，主版仍为 A。见 restored.nssproj、recover.log、recent.png。

## 边界适应性

- 计算视图支持本地二维正向等比嵌套图块，原始文件仍归档。裁剪、外参、镜像和不等比变换不静默近似。block.py 创建旋转 30 度嵌套图块，实算 25 块、51 缝，DXF 保留 ARC。
- check.py 复用 G4-54 的四类 CAD。旧式二维多段线 16 块 33 缝，凸度 22 块 47 缝，凹形 22 块 45 缝。旋转椭圆原始流程未通过，保留失败请求和诊断。前三者和嵌套图块的闭合差均为 0 mm²。
- 原布局对平滑无孔凸环跳过弧长布点。新逻辑仅在紧凑、具有内部空间且无长直段的闭合凸环按既有 560 mm 弧长窗口预留边缘及内区容量。原生绑定、质量门和荒料限制保留。对适用的小型凸环可能提高块数，本次样本从 18 目标到 27，可能限制尺度档差异。其余形状保持原路径。未用图纸名称或区域编号分支。
- rim.log 与 guided.log 为独立 A 风格固定种子 43 对照，1800×1200。调整前两例均无 boundary_min_count，调整后均为 27。圆形 6 块异常变为 local_pass true，27 块 57 缝，围合面积差 0。旋转椭圆 9 块异常变为 2 块，未通过，不导出。未在改动后扫描种子。最后增加长直段排除条件与对应回归，未再重跑相同几何。
- 旧式、凸度、凹形、图块、圆形分别仍有 2、18、7、21、17 处分缝偏差，凹形、图块、圆形面积未过。非施工放行，不能推断所有闭合轮廓必定生成。

## 复现及交接

仓库根目录，按 G4-50 的 PYTHONPATH 配置，QT_QPA_PLATFORM=offscreen。check.py 使用已有布局时只复核，在隔离输出目录做新生成；block.py 后运行 recover.py。固定对照 NSS_FIXED_SEED_TEST=1，rim.py 使用改动前引擎，guided.py 使用本次引擎及相同 circle.dxf 与上轮 ellipse.dxf。所有原始测试结果按文件夹保留。regression.log 为 tests/application 中 test_project_recovery、test_contours、test_preset_library、test_controls_link、test_region_manager、test_ui02、test_paving_controls、test_curved_export、test_cad、test_default_stock_size、test_project、test_import88 和 research/g2_chatgpt/test_multi_outer_source.py 共 54 passed，6 subtests passed。

下一步优先完善跨电脑项目打开和通用导入诊断，不针对单一轮廓反复试跑。Codex 单写至同步，接手先核对 PR 头。
