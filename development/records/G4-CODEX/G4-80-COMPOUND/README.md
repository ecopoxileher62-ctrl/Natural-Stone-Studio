# G4-80 组合编辑
2026-12-31T05:11:06.1619982+08:00 Codex · Codex Desktop Windows · G4-80-COMPOUND-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · 沿采样轮廓连续收口、跨分段变宽缝拆分、重合上次拆分及选组。应用 90 通过，三组 DXF 回读通过，双孔洞仍有 36 条既有偏差。 Codex 单写，检查点为本条所在提交。

基线 fac1d849fb58b0097a4c1086e02b02b9031dbf35。用户要求优先通用编辑。G4-79 的直接并集会继承拆分时改过的外侧弧线，整板可能无法套入荒料。board_edit 保存上次手绘拆分的局部原环、替换弧线和缝宽索引，重合时恢复后重跑整板及共享拓扑校核。须选中受影响的邻板，锁定即拒绝。变宽切口按原弧长位置分配两侧的宽度区段。selection_geometry 沿离散轮廓投影并转交原墙段，不改 CAD 源实体。workbench 多选菜单可选上次拆分涉及的板，在几何编辑中选重合上次拆分，预览确认。只支持本次更新后记录的最近一次画线拆分。其他几何编辑后用历史版本回退。

## 验证与限制
Windows Qt offscreen，仓库根目录、application、src、research/g2_chatgpt 加入 PYTHONPATH。python -m pytest tests/application -k "not fabrication" -q -rs 见 tests.log，90 通过、6 子测试、1 跳过真实生成、14 排除。python development/records/G4-CODEX/G4-80-COMPOUND/ui.py 直接调用桌面对话框、真实编辑进程和项目服务，未自动点击多选菜单。final-ui.log 及同名 PNG、DXF、JSON 记录预览、确认、撤销重做、保存重开、未选板及锁定板逐字典核对、DXF 回读。curve 另测取消退步。
- curve.py 在 G4-30-CURVES/final/concave_hole 的 B 样板上把收口移到相邻采样点间 64% 位置。13 板一孔，0 偏差，围合与覆盖误差均 5.6066262743570405e-15 mm²。zero-assert.log 保留精确零断言失败，脚本对该例另查小于 1e-12，生产门限及原始误差未改。滑动沿离散路径，未验证所有解析曲线或第三方 CAD。
- fixture.py 用 G4-70-BLANK 的 bridge-43 双孔洞真实布局，构造第 227 缝两段宽度的测试输入，由原偏移引擎重建净板。cross 和 rejoin 依次 112 和 111 块，重开拆分项目后重合，全部原环、缝线、分段索引一致，DXF 保留 4.59 和 5.45 mm，围合和覆盖误差均为零，仍有 36 条分缝告警，未施工放行。
- rejoin.py 复测上轮两组拆后重合均成功。原三板合并布局的试切线未产生合格板，见 split.log 与 try2.log，保留拒绝。下一步先用 python development/records/G4-CODEX/G4-80-COMPOUND/split.py 复核原合并实例的合格切口选择，再扩展多步编辑后跨版本重合。P5 取消，性能和 G5 暂停，未发包。
