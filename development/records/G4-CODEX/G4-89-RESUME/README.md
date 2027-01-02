# G4-89 跨版本恢复与中断续做
2026-12-31T20:37:20.9899220+08:00 Codex · Codex Desktop Windows · G4-89-RESUME-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · 多区域中断后按版本续做，五区锁板、批量调缝、恢复及 DXF 回读通过。 Codex 单写，检查点为本条所在提交。

基线 0a6841c67b98918880ad14830e951fa1c3a851fe。planar.py 在单区生成及净板调缝完成后通知工作台。workbench.py 按图纸与来源版本保存原选区、参数、种子、已完成区域及摘要。区域管理可恢复原参数并继续。保留当前版直到提交，取消或异常退出后按完整区域复用。transfer.py 核对中断记录的版本、区域和参数。版本组合按区域继承失败提示，恢复与编辑检查点保留失败记录，旧批次续做不倒退种子。没有改生成路线或门限。

验证环境为 Windows、Qt offscreen，设置 PYTHONPATH 为仓库根、application、src、research/g2_chatgpt，OPENBLAS_NUM_THREADS=1。复测将脚本复制到同级空目录，使用 G4-88-BATCH/mixed.dxf、batch.json 和 refit.json。
- python flow.py run2，五区 128 块，1 和 4 区各锁两块。第 5 区等宽 2 mm、第 2 区不等宽 2 至 4 mm，3 区偏大改标准。两区完成后取消，原版哈希不变，重开后阻止参数冲突，原参数续做只重算第 3 区。保存整图方案、跨版组合、撤销重做、恢复旧版、切换重开后 129 块，各区面积比例通过。未选区及锁定板逐区哈希一致，51 条分缝告警尚在。run2/result.json、final.dxf、resume.png 和项目为最终证据，run1 为加入摘要前的中间验证。
- python crash.py exit，隔离进程在第一项完成且落盘后主动退出 73，再运行 python crash.py recover。跨目录副本保留五版本，恢复参数续做，仅第 2、5 区改变。两份 DXF 均五区双孔，围合与覆盖误差全零。迁移在同一台 Windows 电脑，未做异机和断电实测。
- python switch.py 验证切换版本隔离、拒绝锁冲突、注入错误标记按各区来源继承。测试文件 switch.nssproj 含注入提示。
- python -m pytest tests/application research/g2_chatgpt/test_layout_recovery.py -k "not fabrication" -q -rs，105 通过、6 子测试通过、1 跳过、14 排除，见 tests.log。
限制为普通生成及参数变更批次每个版本保留最近一次中断记录，同一版本发起新生成会取代旧任务。未完成区域从头生成，专用锁板空白重排沿用原恢复机制。下一步优先验证更多区域的连续批量编辑和实机中断迁移。P5 取消、性能和 G5 暂停，不评分，不发包。
