# G4-82 多区与异常恢复
2026-12-31T10:58:19.8960547+08:00 Codex · Codex Desktop Windows · G4-82-RECOVER-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · 跨区独立编辑整批提交、逐区指定历史来源、异常编辑恢复及备份。应用 92 通过，新生成及局部重排和恢复、组合 DXF 回读通过。 Codex 单写，检查点为本条所在提交。

基线 d1766c856c32aeacdb6c190754fdde1ebd1d26ef。按用户要求完善工作台。workbench.py 支持跨区域选板后依次编辑，跳过本区，整批提交、取消或撤销。整图方案表可为各区域指定不同来源，优先于勾选，主版与当前锁定板均受保护。切换主版或对比版会重置选择。每次主动保留或确认校核通过的编辑，写独立原子项目快照。异常退出后从最近与恢复打开编辑恢复或上步编辑备份，另建副本。拖动中及尚未点击保留的试改不保存。正常取消或保存后清理本次临时快照。写入失败保留旧文件。

## Windows 实测与复现
仓库根目录及 application、src、research/g2_chatgpt 加入 PYTHONPATH，QT_QPA_PLATFORM=offscreen。使用开发环境，未在另一台电脑上验证独立包。
- python application/trial_start.py --workbench-check 退出 0，见 start.log。
- python development/records/G4-CODEX/G4-82-RECOVER/fresh.py 用 application/fixtures/two_small_regions.dxf 实际导入及 C 风格双区生成，再单独重排 2 区，1 区内容完全一致。重开导出每区 8 板，围合、覆盖误差均为零。共享缝告警首次 5 条，重排后 3 条。fresh 子目录含项目、备份和生成输出。fresh.png、fresh.json、fresh.dxf 是本次结果。
- python development/records/G4-CODEX/G4-82-RECOVER/ui.py 复用 G4-77-EDIT/two.dxf 和 G4-66-FIELD 的 C 样板，平移复制第二区。进程在保留首步后直接退出，重新打开独立副本，原文件逐字节不变。实测双区编辑、未选与锁定板不变、撤销重做、一区确认后整批取消、跳区、三版本组合、重开。见 final-ui.log、preview1/2.png 及 plan.png。recovered、combined 各 288 块，双区回读围合与覆盖误差均为零，各有 344 条既有分缝告警。未作施工放行。
- python -m pytest tests/application -k "not fabrication" -q -rs 最终见 final-tests.log，92 通过、6 子测试、1 跳过、14 排除。tests.log、recovery.log 保留初测失败。test_project_recovery.py 最初用空布局，项目校验正确拒绝。改用 G4-70-BLANK 双孔洞样板并健全首个快照的版本列表初始化，覆盖写入失败、文件损坏及备份恢复。recovery-final.log 6 通过。
- 下一步先用新构建的 Windows 便携环境运行 --workbench-check，再验证普通账户路径、跨机迁移和真实鼠标操作。P5 取消，性能与 G5 暂停，未发包。
