# G4-45 南京原荒料全图复核

Codex · Codex Desktop Windows · 2026-12-28 · G4-45-NJ-20261228 · PR #103 · codex/g4-visual-1224 · 基线 7fb7960b6660afacbb099d4193c6b95393cf635c

## 来源与处理

用户反馈及 G4-44 第 14 区原荒料失败。沿用南京大区碎拼.dxf、A 原图、密拼、标准尺度、参考图分布、全区 1800×1200 mm。相切尖端的正方形布点越界后退回普通分区，端板有效宽 232.25 mm、长宽比 5.32。arc_sites.py 在正方形不可用时沿两条斜分缝镜像布点，保留端板。reference_partition.py 防止转角调整挪走已保留的节点。planar_worker.py 对多区参考布局面积不合格的区域沿已通过的实际种子复算整板，尖端固定时把首次实测偏差的一部分反馈给可移动的布局。最终判定使用原登记目标、实际面积及原有质量门，不改分级，不改 CAD 外轮廓。失败候选保留在 area-refit，成功替换时保留 before-refit。

## 实测与复现

与 G4-44 相同 Python 环境。仓库根、src、application、development/records 下 G0-LIVE-REGION、G0-FIVE-JUNCTIONS、AB-VISUAL-RESTORE、NSS-NATURAL-SEAM-QUALITY-001 以及 research/g2_chatgpt 加入 PYTHONPATH。设置 OPENBLAS_NUM_THREADS=1、PYTHONUTF8=1。在独立空目录复制脚本和原图复测，避免沿用已有输出。运行 full.py 逐区生成全图，初始种子 43，按既有恢复策略记录实际种子。首批脚本误读 final 目录，见 full.log，修复路径后续跑见 resume.log。全图均为本批新算。第 14 区最终版本再以 NSS_FIXED_SEED_TEST=1 执行 feedback.py，取消该变量后运行 check.py、audit.py、areas.py。check.py 使用 feedback/14 与本批 full 中其他 24 区，重生 25 区使用种子 44。NJ-hashes.json 比较所有字段。audit.json 含逐区源轮廓回读、缺陷、孔洞及围合面积差。areas.json 由各板真实轮廓面积独立复算。

第 14 区最终 35 块，端板有效宽 595.25 mm，长宽比 2.389，切割检查通过。P/M/S 面积 36.39% / 47.70% / 15.91%。full/14 下比例合格但几何失败的中间候选未采用。rim、small、discrete、pairs 为未采纳实验。相邻合板在第 25 区没有合格组合。no-module.log 为撤回试验补丁后导入失败，已将独立实验移入 pairs.py 并复测。regression.log 记录 36 通过，1 跳过，23 子测试通过。性能优化和 G5 暂停。
重生前后实测
南京全图 1800×1200 原荒料 25 区生成，14 区通过。面积分级 19/25，3、4、6、9、21、25 区未过。25 区局部重生其余 24 区完整数据一致。前后 1108 面、2486 缝、1 孔，围合差 0 mm²，全图 P/M/S 32.38% / 49.74% / 17.88%。仍有 648/650 处分缝偏差，未通过正式施工验收。21 区含失败复核用时 659 秒。下一步先处理 3、6、25 区弧边小板过密。性能和 G5 暂停。
