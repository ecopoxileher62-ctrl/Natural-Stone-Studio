# G4-90 大批量连续编辑与迁移
2026-12-31T21:35:09.6698660+08:00 Codex · Codex Desktop Windows · G4-90-GROUPS-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · 区域勾选组、取消后即时迁移修复，南京 25 区连续编辑与独立 DXF 回读通过。 Codex 单写，检查点为本条所在提交。

基线 bb59e729899ff01b5f85a491c6a35075a70359ac。workbench.py 增加命名勾选组、按组选择及排除锁定区，换图时清空组。transfer.py 校验组成员及记录组、批次数。取消后忽略排队到达的完成消息。打开中断项目提示进度。tests/application/test_migration.py 覆盖无效组、迁移目标不被覆盖和取消后直接迁移。
- 问题来源为南京 25 区首轮 send.log 和 first。已完成 4 个区域后取消，内存净板坐标为 tuple，项目回读为 list，副本校验失败。中断进度写入时转为实际 JSON 表示，不降低严格回读要求。
- 使用 G4-52-BATCH/batch.nssproj 既有实测铺装，非全图从零生成。在同级空目录复用脚本，Qt offscreen，python workflow.py send second。区域 1 和 4 各锁两块，1 至 22 排除锁定区后保存主组 20 区及间隔组 10 区。等宽 1 mm 完成 4 区后取消，原布局哈希未变。立即迁移通过，second/original.nssproj 为中断源，transfer.json 的哈希对应接收端续编前的瞬时副本。
- v0.3.9 便携 Python 3.12.10 -I workflow.py receive second 加载本分支源码。中文空格和 & 路径重开，续做其余 16 区，10 区改不等宽 1 至 2 mm，撤销重做、保存重开。second/before.json 与 audit.json 记录逐区哈希，5 个未选区及锁定板保持，全部原轮廓与共享缝保持。second/batch.nssproj、plan.dxf 为终版。既有 653 处分缝告警未处理，不作施工放行。
- python verify.py second 独立回读，26 条原边界、2384 条共享缝和 1069 个唯一编号，25 区围合及覆盖误差零。restricted.ps1 使用便携环境执行 standard.py，隔离模式非管理员 Windows Qt 实际重开、勾选组、另存及重开通过。该脚本清空 PATH，独立回读在新 shell 中执行。groups.png、standard.log 及普通用户目录留证。仅同机跨环境，没有异机验证或新打包。
- python -m pytest tests/application research/g2_chatgpt/test_layout_recovery.py -k "not fabrication" -q -rs，107 通过、6 子测试、1 跳过、14 排除。下一步在新构建的独立包中验证普通权限全流程及异机迁移。未改评分或质量门，P5 取消，性能与 G5 暂停。
2026-12-31T21:35:45.3667757+08:00 Codex · Codex Desktop Windows · G4-90-GROUPS-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · 修正取消时完成数量表述，排除自动轮换备份及本机最近路径缓存，保留全部实测项目、失败输入和输出。 复核 71db810 远端可取，下一步独立构建验测。Codex 单写。
