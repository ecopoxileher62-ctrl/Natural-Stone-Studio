# G4-79 曲线收口和不等宽缝拆并
2026-12-31T02:59:15.2359898+08:00 Codex · Codex Desktop Windows · G4-79-RIM-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · 沿曲线收口、变宽组合缝分段保宽、连续拆分继承宽度。应用 88 通过，三组 DXF 围合和覆盖误差为零。拆后重合仍可能被拒绝。 Codex 单写，检查点为本条所在提交。

基线 f0c388d12dc59afeb8ddcf499edd25b9ac142fff。承接 G4-78 的手动编辑反馈。selection_geometry 沿原有采样点转交墙段，保留边界和孔洞。只在平缓段移动，不跨其他收口。board_edit 使用修改前实际总板面积计算份额，对齐生成器，消除 CAD 解析面积与离散面面积之差导致的误拒。保留原覆盖与面积完整性校核。拆分沿用原缝宽和连续偏移，合并保存原缝段宽度索引及方向。paving_controls 重建净板并校验，workbench 显示，planar 输出一条分段宽度 PL 并逐段回读。

## Windows 桌面实测
仓库根目录及 application、src、research/g2_chatgpt 加到 PYTHONPATH，QT_QPA_PLATFORM=offscreen。python development/records/G4-CODEX/G4-79-RIM/ui.py 直接调用 Qt 对话框与真实后台，检查预览、提交、撤销重做、保存重开、未选和锁定面字典相等、DXF 回读。曲线另测退步取消。见 ui.log 和同名 PNG、DXF、JSON。复用已有生成样板，未做新生成或其他 CAD 软件验收。
- curve.py 用 G4-30-CURVES/final/concave_hole/1/layout.json 及 G0-CURVE-SUPPORT 原凹边孔洞图。B 13 块，1 孔，0 偏差。拖动约 4.71 mm。旧 guided-circle 分级未通过，仍禁止编辑。
- variable.py 把 G4-66-FIELD 的 A 120㎡标准样板用原引擎设为 3–8 mm。原三板组合影响 Pw30 被拒，见 variable.log。python development/records/G4-CODEX/G4-79-RIM/probe.py development/records/G4-CODEX/G4-79-RIM/variable.json 取可通过的另一组。merge3 三合一后 203 块，155 条偏差，单条共享 PL 回读 3.59 和 5.89 mm。
- double 用 G4-70-BLANK/bridge-43.json 及 G4-78 两刀，113 块，2 孔，36 条偏差。以上围合和覆盖误差均为 0，偏差告警与施工验收独立。
- python -m pytest tests/application -k "not fabrication" -q -rs 见 final.log。88 passed、6 subtests、1 跳过真实生成、14 排除。selected.log 含宽度索引覆盖异常测试。ui.log 在最后补充连续缝合并索引处理前生成，该补充后已重跑应用测试。
- 局限及下一步。运行 python development/records/G4-CODEX/G4-79-RIM/reassemble.py 回放双孔洞两组拆后重合的拒绝。trace.log 第一组有效矩形适配超限，第二组仅定位在整板校核。原样回退用撤销。切口落在分段变宽的组合缝上仍拒绝，下一步保留跨段宽度来源并拆分索引。P5 取消，性能及 G5 暂停，未发包。
