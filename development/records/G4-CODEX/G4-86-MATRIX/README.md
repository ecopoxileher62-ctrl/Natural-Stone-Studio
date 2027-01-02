# G4-86 跨边界与尺度联调
2026-12-31T17:08:33.0666973+08:00 Codex · Codex Desktop Windows · G4-86-MATRIX-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · P1 复杂轮廓跨尺度联调，15/15 几何及 DXF 通过，13/15 面积达标，局部重生成保留其他区。 Codex 单写，检查点为本条所在提交。

基线 a39e5f4262b59d2ab8532bd1a63ffb30c3ee94cd。planar.py 将预检孔数传给生成器。planar_worker.py 在原有面积不达标的整板复核中，对带孔参考布局启用面积差反馈及非锥形接触点协调，覆盖 D/E 标准档。保留原几何与分级双重检查。未改评分、门限或重试次数。

- 同一 holes.dxf、E 标准 1800×1200、43，G4-85 alternate/4 与 runs/4 相比，P/M/S 从 26.15/65.26/8.59% 到 33.84/53.43/12.73%。分缝告警 27 增至 30，未作施工放行。
- 复现使用仓库根、application、src、research/g2_chatgpt 加入 PYTHONPATH，OPENBLAS_NUM_THREADS=1，脚本放空输出目录并拷贝同目录三张输入。python matrix.py 4 0 2 1 3 5 6 7 8 9 10 11 12 13 14 后运行 python summary.py。三种形状和尺度轮换，两档荒料交叉，非全因子。run.log、summary.json、runs 各含实测过程、结果与 DXF。shape_repair 表示留存过失败种子报告，seed 为实际种子，refit_accepted 为整板面积调整被采用。
- 13 组使用原种子 43，11 B 偏大双凹口与 12 C 偏大双孔自动恢复至 44。5 A 偏小双孔调整稿有 3 块异常包含超荒料，10 A 偏大狭长调整后面积仍超带，均保留原布局并标注面积异常。
- partial.py 双区 C 标准 1800×1200，单改一区为 A 偏小 1500×1000。首次测试脚本误读 cells 字段，见 partial.log。已更正为 faces，复用两区原版再实际单区生成，见 verified.log、partial/audit.json。第一区 13 至 30 块，第二区 20 块哈希一致。verify_partial.py 独立回读首次落盘结果，见 partial/readback.json。两版全图围合与覆盖误差均零。
- python -m pytest tests/application -k "not fabrication" -q -rs，95 通过、6 子测试通过、1 跳过、14 排除。新增孔数断言。下一步按 summary.json 未达标类型对比面积调整前后荒料可切性及狭长域块数约束，先通用解决。P5 取消，G5 和性能暂停，未发包。
