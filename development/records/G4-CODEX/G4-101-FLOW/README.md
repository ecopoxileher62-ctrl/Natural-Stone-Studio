# G4-101 复杂边界、留缝、连续编辑及平面 DXF 联调

Codex，Codex Desktop Windows，G4-101-FLOW-20270102，PR #103，#85、#100，基线 d6ec05e92ff67437f510880638fd26b3c96a7497。用户要求以可用功能优先。提速和 G5 暂停，P5 取消。无评分、候选、质量阈值变更。

## 修改和复测

- services/planar.py 的计算副本删除轻量多段线中相邻同坐标的零长直段，保留下一点的凸度与宽度，不吸附近点。输出强制标准层可见、解冻，清除覆盖层色的真彩色及边界实体隐藏属性，回读检查。tests/application/test_joint_flow.py 复现重复点后紧接圆弧、原图同名冻结关闭图层及红色覆盖。unit.log 2 项通过。
- 修复原调缝流程丢弃 joint_parts 和 joint_runs 的问题。连续拆分、合并的分段及拆分历史一同保留。改变不等宽范围时从现有种子宽度池中为连续段分配同宽且未占用的索引。找不到时拒绝操作，原方案不变。重算净板并回读，统一保存坐标列表。
- Windows 仓库根设置 PYTHONPATH 为根、application、src、research/g2_chatgpt，OPENBLAS_NUM_THREADS=1，QT_QPA_PLATFORM=offscreen。在同级新目录放入本目录脚本及 mixed.dxf，依次运行 batch.py、flow.py、edit.py、retune.py。输入来自 G4-88-BATCH、G4-70-BLANK、G4-78-SHAPE、G4-80-COMPOUND 和 G0-CURVE-SUPPORT。不是五种风格与每种边界的全部组合。
- batch.py 用种子43，A 凹形双孔、B L形、C 变宽狭长、D 凸度弧边、E 斜边，从零密拼，五区全部成功。flow.py 锁定第一区石板，注入第二区错误缝宽，保留失败区和锁定区，修正并调缝，三区和五区等宽、二区和四区不等宽。重开真实项目核对全量数据。项目迁移/report.json 五区面积比例均通过。完整平面.dxf 共128板270缝，覆盖与围合误差均0，53处偏差保留，未施工放行。此处仅同机重开。
- edit.py 桌面操作预览、取消、撤销重做、保存重开、曲线收口及双孔分段拆分重合，curve/cross/rejoin 含界面截图、项目、回读和图纸。曲线13板围合及覆盖误差均约5.61e-15平方毫米，双孔112/111板均为零。retune.py 两套已编辑几何分别切换密拼、5毫米等宽、2至9毫米变宽，6份DXF均回读为零，未改原板环和中心线。
- 本次为分支源码验证，没有发布安装包，未用第三方CAD或其他电脑验收。下一步从实际用户新增失败文件验证未覆盖的曲线组合及跨项目编辑，继续保持失败保护。
2027-01-02T03:40:53.7064901+08:00 Codex · Codex Desktop Windows · G4-101-FLOW-20270102 · PR #103 #85 #100 codex/g4-visual-1224 · 修复重复点、组合调缝及DXF显示。五区128板全部生成，53处分缝偏差。编辑保存及回读通过。app.log 排除 fabrication 后121通过1跳过14未选。记录 development/records/G4-CODEX/G4-101-FLOW。下一步扩展曲线组合实际图验证，提速及G5暂停。 Codex 单写，提交为本条所在提交。
