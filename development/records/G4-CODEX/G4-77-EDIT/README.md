# G4-77 选板几何编辑
2026-12-30T22:22:58.5739464+08:00 Codex · Codex Desktop Windows · G4-77-EDIT-20261230 · PR #103 #85 #100 codex/g4-visual-1224 · P1 选板拖动共享节点、指定拆分切口和弓高、同区批量移动内部节点。预览确认/取消、未选与锁板保护、撤销重做、重开、DXF回读通过。下次先用复杂孔洞复核自定义拆分与批量变形，后续按实机反馈处理。v0.3.8未改包。 Codex 单写，检查点为本条所在提交。

基线 5cef5dd92e3235c689b6cc4bda885c7b11863be7。按用户要求先完成大功能，不做评分，P5取消，性能和G5暂停。修改 workbench.py、board_edit.py，增加 selection_geometry.py 与 tests/application/test_selection_geometry.py。

编辑石板 → Shift 点选或 Ctrl 框选追加 → 多选 → 拖动节点 / 画线拆分 / 批量变形。一次处理同一区域。节点模式联动三条缝，批量模式同步平移选区中可动的内部三岔点，选区边界固定。已登记偏差缝、原始外边界及锁定板不作为可动节点。拆分先指定目标板及切口邻板，弓高0自动选择弧线，非零为有向弓高，可指定偏起点、居中或偏终点。切口吸附目标板轮廓，过短边及不满足板形、分级、接缝、荒料、围合等要求的方案拒绝。红线是拖动预览，自动弧线在松手校核后显示实际形状。确认才提交，每次试改从原版开始。未选板在计算时按锁定保护，保留原锁定集合。
## 实测
在 Windows Python 3.12，PYTHONPATH 含仓库根、src、application、research/g2_chatgpt，QT_QPA_PLATFORM=offscreen，OPENBLAS_NUM_THREADS=1。依次运行本目录 cases.py、ui.py、bow.py、holes.py。用 G4-66 C 样板和 G4-29 CAD 平移复制双区，cases.json 固定手势。cases.log 为开发期可行节点筛选，135次候选因原有偏差或新弧限制被拒，随后增加节点过滤。指定弓高的居中弧在原切口被拒，增加弧顶偏移控制后用 -60.93 mm 偏终点复验，逐点一致。first-ui.log 为早期记录，ui.log 为最终 Qt 鼠标模拟，含校核中取消、通过后取消，原版本未变。node、group 各288板，cut、bow 各289板，均验证原锁定板、未选板、第二区不变，撤销重做、保存重开、DXF回读，两区围合和覆盖误差0。对应 PNG 为实际画布。holes.py 用 G4-70 双孔3–8mm不等宽样板，111板节点移动，未选净板数据不变，DXF围合覆盖误差0。保留原有偏差提示，双区344处、双孔36处，非施工验收。
python -m pytest tests/application -k "not fabrication" -q -rs 结果82通过、6子测试通过、1跳过、14排除。未重跑整图生成，未发包，未做实体桌面人工验收。批量功能为选区内部节点联动，不包括跨区域任意仿射变形或自由多段手绘。
