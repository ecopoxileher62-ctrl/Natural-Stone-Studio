# G4-88 混合边界多区域批量生成与恢复
2026-12-31T18:36:45.1581261+08:00 Codex · Codex Desktop Windows · G4-88-BATCH-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · P1 五区混合图面积及几何通过，批量改动隔离与失败重试修复。 Codex 单写，检查点为本条所在提交。

基线 f5f3c8118005a2fdc18d944b81f26a92a5431a94。planar.py、workbench.py 统一实际变更选区，跳过的区域不再清除待重试记录。无效参数留给单区预检。planar_worker.py 对 A 参考标准档非锥形带孔未达标布局，避免初始面积偏差和孔洞整板求解重复补偿，从原目标开始，并纳入荒料长宽约束。几何和面积都通过才接受。无评分或硬门改动。
- 仓库根、application、src、research/g2_chatgpt 加入 PYTHONPATH，OPENBLAS_NUM_THREADS=1，QT_QPA_PLATFORM=offscreen。复制脚本及 mixed.dxf 到空目录，依次运行 batch.py、refit.py、summary.py、recovery.py、ui.py。batch.py 初跑时 A 区尚未修订，最终代码重跑可能在整批内已达标。批量初版 all、batch.json、audit.json，修订后只再算 A 区见 refit 和 start.dxf。summary.json 按区列出真实请求及前后面积份额。
- 凹口双孔、L 形、变宽长条、凸度弧边、斜边五区，初版 4/5 面积达标，A 区复核后共 128 块，5/5 面积和几何通过，原 CAD 均保持，种子均为 43。A 大板从 22.35% 至约 37.6%，分缝告警 19 增至 23，五区合计 53，未作视觉或施工验收。非全因子，未重跑前次 15 组。
- recovery.json 中第二区反向缝宽预检拒绝，第五区等宽 2 mm 提交，其他四区哈希未变。第二区按原参数重新生成后数据与原布局一致，第五区调缝保留。start、partial、retry 三份全图 DXF 分别保留两孔和五区，围合及覆盖误差均为 0。
- ui.py 在双区 Qt 离屏实测中注入读取故障，验证新建及已有铺装失败、定位、忽略未变区、成功调缝后保存重开保留错误、单独恢复、未选区逐字段保持及整图回读。见 ui.log、failure.png、repeat、result.json。
- python -m pytest tests/application research/g2_chatgpt/test_layout_recovery.py -k "not fabrication" -q -rs，103 通过、6 子测试、1 跳过、14 排除。新增 test_region_manager.py 两例。下一步先用混合图验证跨版本恢复后批量变更和取消。P5 取消，性能与 G5 暂停，未发包。
