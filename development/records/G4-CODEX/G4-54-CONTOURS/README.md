# G4-54 通用轮廓与按图层导入

Codex / Codex Desktop Windows / G4-54-CONTOURS-20261228 / PR #103 / #85 #100。基线 36a4ef47fc56b609bdfaa74de81e1bf6cca4c76c。用户明确优先工具完整性和任意轮廓适应性，避免按客户图纸或区域逐点修补、反复消耗额度。优先用不同类型的小样验证共性，实际大图保留作集成回归。性能、G5、细部调参暂停。

## 实现

原先桌面把每个实体单独闭合，导致散线、圆弧组成的一个轮廓被当作多条路径，影响选区、孔数及边界容量估算。多实体闭环现在复用已有拓扑遍历输出，原生实体与句柄仍用于生成及导出。默认分区契约未改。修复旧版围合检查将去除重复端点的三顶点环跳过的问题。识别时跳过文字、标注与引线，不自动删除疑似多余的几何线。按图层导入支持多选、检查区域孔洞数和净面积，勾选更改后必须重新检查。项目保留完整原件和图层选择，分区方案摘要区分不同选层。

## 实测

项目根目录按 G4-50 的 Python 路径设置，QT_QPA_PLATFORM=offscreen。run.py 创建小型 CAD 输入，ui.py 验证混合图层项目。只用登记的 A 原图生成，无客户轮廓特判。

- run.log 中乱序反向散线、混合线弧、孔中岛、凹形、旋转椭圆、凸度多段线、旧式二维多段线共七组识别通过。0.001 mm 断口和自交拒绝。仅前两组跑完整生成和 DXF 回读，分别 21 块 46 缝及 25 块 51 缝，围合面积差均 0。分别有 9、16 处分缝偏差，散线样本面积比例未过，未放行施工。见 segments.json、arc.json 和对应 plan.dxf。
- ui.log、picker.png、canvas.png、layers.nssproj。辅助线误选时拦截，指定外轮廓与孔洞层后 2 区 2 孔，重开验证原件一致与四个选区点。按层导入需用户勾全必要边界，未选择图层中的孔洞不会生效。未覆盖任意曲线的完整生成保证，未自动解块或修补无效几何。
- tests.log。tests/application 中 test_contours、test_preset_library、test_controls_link、test_region_manager、test_ui02、test_paving_controls、test_curved_export、test_cad、test_default_stock_size、test_project、test_import88 和 research/g2_chatgpt/test_multi_outer_source.py 共 49 passed，6 subtests passed。

下一步优先完善通用项目恢复及混合图纸边界选择，按风险复用小样。Codex 单写至同步，接手核对 PR 头。
