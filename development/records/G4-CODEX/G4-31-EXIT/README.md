# G4-31 评分进程回收、角部拓扑与多区域

Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 / 2026-12-27，PR #103，关联 #95、#100，codex/g4-visual-1224，基线 800f4603fdfea88cdea2b3613eabcd2505cd685f。提交可由 git log -1 -- development/records/G4-CODEX/G4-31-EXIT 查看。G5 和逐缝处理暂停，未发包，未放宽验收。

## 问题与处理

上轮 G4-30-CURVES/cross/C1800/1 已落盘拒绝报告，最后一个评分子进程未退出。原生 Windows 等待的底层诱因没有确定。原 finally 同步等待进程池且无回收上限。现在完成或失败后单独回收，等 8 秒后仅终止本池仍存活的子进程，另等 3 秒。回收异常不触发换种子。桌面轮询额外监视回收阶段，超过 20 秒走原有任务树清理，计算预算和搜索不变。Windows 3.12 实测，进程句柄枚举使用 CPython 的 _processes，版本升级需复核。exit_check.py 短超时测试和 inject.py 真实子进程故障注入均无子进程残留。后者在 90 秒挂起任务存在时注入生成失败，9.55 秒返回原始拒绝，未生成布局。日志见 injection.log 与 injected/。这是故障模拟，未断言重现上次底层原因。

C 120㎡，1800×1200，种子 43，G4-29 B43.dxf。上轮内部 owner 33 拥有两条外墙和一条内缝，违反至少四条拓扑边的要求，即使曲线计数为五仍须拒绝。initial.log 记录原始连接。现在矩形分区在优化前交换角部邻板的短外墙边，创建三板共用节点，复核局部并集与重叠，边界角点不动。33 现与 91 和 11 两板相邻，实际宽 542.43 mm，旋转能切出。144 块，387 缝，围合及重叠面积误差均 0，最大板限制边余量 15.9 mm，P/M/S 面积 36.79/47.65/15.56%，仍有 176 处分缝偏差。[C 样板](faster/C1800/plan.dxf)

多区域每区至多 20 块时纳入整板分档，矩形按求解中的最大面积板更新裁切锚点，反馈面积误差。CPU 逻辑核数至少 4 且各区外面积不超过 12㎡ 时并行两个独立区域进程，顺序汇总，失败通知同批取消。两个 6㎡ B 区域各 16 块，1200×1200，种子 43，不等宽 3–8。上轮 44 下 40.55/43.68/15.78% 越界，本轮 43 下两区均为 35.15/50.32/14.54%，限制边余量 1.94 mm，每区仍有 2 条偏差。[双区域](faster/two_small_regions/plan.dxf)

## 性能和复核

Windows 实测秒数包含生成和导出回读。各组单次计时，存在其他负载，不代表多次中位数。fixed 是修复角部后、加速前的可用基线。未拿历史失败等待时间来算提速。

|任务|对照|结果|核验|
|---|---:|---:|---|
|C 120㎡|219.765|147.812|fixed 对 faster，提速后生成 147.515 秒，评分池回收约 0.39 秒|
|双区域|19.890|10.172|serial 对 parallel，同一求解；最终 faster 并发复测 11.031 秒|

共享缝候选仅进行是否合格的布尔判断时，先检查完整围合及双有效边门、分级，再验证用户实际荒料。去掉不参与布尔结果的历史 1170×570 试件计算和尖度统计。最终整板和全网验收仍采用原流程。owner_equivalence.py 对原判据做 1000 次对照（997 真、3 假），结果相同。check.py 逐项比对前后板面、共享缝、编号、宽度、比例及偏差。audit.py 从磁盘回读所有已输出的 DXF，详见 audit.json。corner 为只交换角点时的失败，grouped 为未校正最大板前的比例失败，leader 是修正后试验。

复现沿用 G4-29 的 PYTHONPATH 和依赖，在同级新目录复制脚本，运行 python run.py faster C1800 two_small_regions。历史阶段文件保留，不覆盖。compare.py 仅在测试进程设置逻辑核数来选择串行和并行。根目录 python -m pytest tests/application research/g2_chatgpt/test_worker_corner.py research/g2_chatgpt/test_arc_sites.py research/g2_chatgpt/test_reference_partition.py research/g2_chatgpt/test_shared_seam_runtime.py research/g2_chatgpt/test_planar_speed.py -q，71 通过，1 跳过，11 子测试通过，保留弃用警告。未覆盖全风格及全部边界，未作施工放行。

下一步读取 faster/C1800/1/phases.log，优先剖析共享缝校核 116.23 秒和窄缝腾角 22.70 秒的重复计算。保留全候选及全部门槛。Codex 单写至推送，换端先核对 PR 最新头和工作区。
