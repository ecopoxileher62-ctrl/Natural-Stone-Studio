2027-01-01T12:02:23.3894397+08:00 Codex · Codex Desktop Windows · G4-95-QUEUE-20270101 · PR #103 #95 codex/g4-visual-1224 · 恢复中断检查点。首阶段未消耗随机数时复用有效预测，队首失效就地复核，保留候选及质量门。C 36.89/35.31 秒，E 116.45 秒，compare.py C C2 E 对照 G4-94 全布局一致，双缝宽 DXF 回读通过，8 项测试通过。下一步处理重复整板校核。 Codex 单写，提交为本条所在提交。

## 复测与复现

PR #103，关联 #95。2027-01-01 上海时间，Windows，Python 依赖沿用 G4-94。基线 876bcb99，恢复点 3323b7c0。根目录 PYTHONPATH 包含根、application、src、research/g2_chatgpt，OPENBLAS_NUM_THREADS=1，PYTHONUTF8=1。本目录 bench.py 新输出目录 C 或 E，计时为 planar.generate，DXF 回读和再次调缝另计。compare.py C3 C4 E2 对比相邻 G4-94-SEARCH 下 C3 和 E3 的完整布局、两轮分缝改动和未解析列表、两种缝宽回读误差。各结果的 worker.log、phases.log、size-generation-trace.json 保留实际计时及搜索数。E 的停滞窗口沿用 G4-94 的实测校准，次数随负载变化，未调整候选家族、顺序、搜索预算或质量阈值。

base 开启 NSS_PROFILE_QUEUE=1；trace 另对序号为 23 倍数的首次 _shared_trial 做 cProfile，采集数据在 profile/ 和 profile.txt，耗时含插桩。first 为随机预测修正原型，inline 增加队首本地复核。C、C2、E 是恢复点实测。中断后核实 8 项独立测试已通过，详见 speed-tests.log。C3、C4、E2 为继续开发的结果。

队首直接复核计入 front_wait。pending_wait 是等待旧任务交回可复用记录的时间。invalid_owner 和 invalid_rng 可能重叠。submitted 含本地重放，不能当作搜索候选数量。重放按共享缝、候选阶段、随机状态和双侧版本约束复用。只保留未变化一侧的判断。成功提前结束的阶段标为 Prefix，若上次的入选项失效，则从相同随机快照重建并顺序遍历未测尾部。未变侧已明确拒绝的同一几何仍拒绝。独立测试覆盖随机状态、ABCDE 候选坐标、完整质量判定、原入选项失效后续接。
## 最终结果

C 120㎡ 1800×1200 种子43，G4-94 基线35.174秒，新版两次34.504和30.086秒，均值32.295秒。队首等待14.022→9.062/8.737秒，随机状态失效115→35/35，所有者失效151→148/147。E 74.087394㎡ 1200×900 种子47，113.450→104.756秒，队首14.843→8.927秒。E 的后备重选等待从0.221增加到1.913秒。无稳定大幅提速结论。共三次全布局逐项一致，六次 DXF 回读围合覆盖误差均0。final-tests.log 为 test_planar_speed.py 的9项测试，app.log 为 tests/application 和布局恢复、停滞、荒料限制测试，119通过，1显式实测跳过，14项 fabrication 排除。无新包，G5暂停，不处理分缝偏差。下一步定位 C 相邻板版本变化后仍需重放的任务和 E 后备重选排队，继续核对完整输出。
2027-01-01T12:08:04.1923537+08:00 Codex · Codex Desktop Windows · G4-95-QUEUE-20270101 · PR #103 #95 codex/g4-visual-1224 · 保留已验证候选前缀，失效后继续遍历未测尾部。C 34.50/30.09秒，E 104.76秒，布局一致，6次DXF通过。119+9测试通过。下一步定位相邻板版本失效。 Codex 单写，提交为本条所在提交。
