# G4-84 复杂区域生成与失败恢复
2026-12-31T14:26:46.6415940+08:00 Codex · Codex Desktop Windows · G4-84-REGIONS-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · P1 复杂单区复核、区域预检、失败定位及单区重试。15 组小样均有 DXF，13 组面积达标，双孔 B 小及 E 标准仍需处理。 Codex 单写，检查点为本条所在提交。

基线 8da8494dceba1f79b23c100e01ff450d237c4ef4。用户 v0.3.9 试用期间推进 P1。planar.py 生成前逐区检查外环、孔洞、有效面积、风格、荒料及参数，标注狭长和凹形特征，不改原图。桌面工作台启用分区隔离，个别区域失败只保留该区旧版或留空，成功部分提交为一个版本，主动取消不提交。失败信息随对应版本保存，区域管理可预检勾选区、定位、单独重试。保留旧版时提示导出风险。planar_worker.py 对复杂单区启用原有整板面积反馈复核，保留已经启用的节点和边界接触协调。没有更改评分或质量门。

## Windows 开发环境实测
仓库根目录与 application、src、research/g2_chatgpt 加入 PYTHONPATH，OPENBLAS_NUM_THREADS=1，QT_QPA_PLATFORM=offscreen。
- matrix.py 新目录名 0 1 2 3 4 5 6 7 8 9，另用 alternate 0 1 2 3 4 换尺度，重复时使用独立工作副本或新输出目录。输入 concave、holes、strip 三个 DXF，五风格，1800×1200 与 1200×900，三档尺度覆盖，非全排列，起始种子 43。比较见 comparison.json。baseline 对 revised 同十组，面积通过 8 到 9，其余九组面数据相同。A 凹形大板面积从 24.58% 到 35.30%，告警 9 到 13。另五组 alternate 通过 4。15 个不同配置均 local_pass 且回读围合和覆盖误差为零，非正式放行。contacts 是保留边界协调后的 B 小复测，不另计。首轮十组在追加接触协调选项继承前执行。B 小和 E 标准双孔的面积替代方案遇到 Source curve gap，未采用失败结果。保留原设计和未达标标记。不能将这些小样推及全风格 120㎡。
- initial-ui.py、ui.py 在 two_small_regions.dxf 注入第一区读取异常，实际生成其余区。项目重开后区域管理预检与单区重试成功；已有结果再失败时旧区保持，单独重试后另一区逐字段不变。final-ui.log、failure.png、result.json、out.dxf 及 repeat 项目，原始运行在 fresh。最终 16 块，5 条分缝告警。此为受控故障验证。
- python -m pytest tests/application -k "not fabrication" -q -rs，94 passed、6 子测试、1 跳过、14 排除。补充区域预检入口后复跑 test_region_manager、test_batch_repack 和 test_project_recovery，13 passed。见 tests.log、targeted.log。没有重建试用包。
- 下一步先对比 revised/1 与 alternate/4 的 area-refit 边界区间交接，优先修通用的边界接触处理，保持原 CAD 和硬门。P5 取消，性能及 G5 暂停。
