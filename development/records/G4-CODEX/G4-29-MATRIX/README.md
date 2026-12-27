# G4-29 规模、比例、分布、接缝与裁切联合实测

Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 / 2026-12-26 至 27。PR #103，codex/g4-visual-1224，基线 4cd4e345ada24f538bf8fdb4450517084081c3ad，关联 #95、#100。用户决定暂停逐缝试验和 G5，继续桌面控制与几何验证，未发布。

[逐组数据](RESULTS.md) · [净板、目标、实际种子、邻接和分缝指纹](summary.json) · [回归](regression.log)。文件所在提交可用 git log -1 -- development/records/G4-CODEX/G4-29-MATRIX 定位。

## 输入和复现

使用上一轮 G4-28 记录的 Windows Python 与 PYTHONPATH，单线程 OpenBLAS。原始 G4-21 输入 original.dxf SHA256 a7b1b378deadf306a1cb3175991ca7bc8e45c06d79311bacf3a8d947278c1ab4。实际输入 B43.dxf 为 G4-27 同样板的区域文件，文件元数据有差异。preflight.py 验证毫米、闭合、单一 PL 与全部顶点含凸度完全一致。12000×10000 mm。风格逐项核对已登记的原图哈希。每组使用桌面 planar.generate 和 export_plan，全程并发，秒数不可作单机串行性能基准。

在空输出目录复制本目录脚本和两份输入，保持相对目录结构。运行 python preflight.py、python matrix.py、python extended.py、python recovery.py、python fit.py、python summary.py、python table.py、python readback.py。matrix.py 初版结果来自修正前，复跑历史用基线代码。extended.py 以 NSS_FIXED_SEED_TEST=1 禁止回退，保留真实拒绝；桌面默认仍按原流程恢复。每个任务 result.json 记录请求、生成时间、输出、失败信息，区域子目录含实际几何、日志、拒绝明细和种子。desktop- 为原桌面流程复核，fit- 为修复后固定种子重测，不合并统计。

## 发现与修复

B 1200×1200，43，九个单变量条件。large、more_large、more_small 初测未能切出 2、1、1 块，后两组另有细长板。原流程换到 44 的成功样本单独保留。原布局按最窄方向计另一边的代价，最大面积目标另有旋转余量，其他板缺少同一旋转角的双边余量。现在 B 偏大或调整大小面积倾向时，在原求解内对全部板的成对投影求最小超限量，规划留 5 mm，收紧长宽比目标并匹配薄板代价梯度。连续旋转裁切终检不变。三个 fit- 重测在 43 均通过原几何、面积和回读检查。其他档保持旧目标和运算顺序。九组最终 278–361 块，限制边余量 0.7–20.6 mm。面积目标是软约束，穿插使直接 P/S 邻接由 88 到 89，S/S 由 61 到 65，并未充分改善小板聚集。

密拼、等宽 5、不等宽 3–8 共用同一 856 条中心线，读回范围 0、5、3.02–7.98 mm，扣缝面积 0、1.7147、1.8872 ㎡。按原设置重建净板检查净面积、净板轮廓和编号。只作二维试用。回归命令 python -m pytest tests/application research/g2_chatgpt/test_reference_partition.py research/g2_chatgpt/test_shared_seam_runtime.py research/g2_chatgpt/test_planar_speed.py -q，65 通过、1 跳过、11 子测试通过，保留弃用警告。

ABCDE 120㎡ × 1200×1200、1500×1000、1800×1200，B1200 复用 standard。43 下 13/15 回读，11/15 同时满足面积门。C1200 中板 44.75%，D1800 中板 55.45%，C1800、E1500 各有一块异常。七个复杂样本 43 下仅 spline 通过；原流程在 44 下恢复圆弧、单孔、双区域，后两种中的双区域与圆弧面积越界。bulge、ellipse 有效边问题及 concave_hole 折叠和近四岔仍有阻断。详细失败以每次报告为准。所有偏差保留，未作视觉或施工放行。

## 2026-12-27 最终复核

Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99，承接 24b0bd568dcb560d2d95eabc8f4a9f6d8a5cbea5。desktop-C1800 与 desktop-E1500 都由 43 自动恢复到 44，分别 144、306 块，面积与结构回读均通过。按桌面允许恢复统计，矩形 15/15 有二维图，13/15 同时满足面积门。固定 43 的口径仍为 13/15 和 11/15。共 41 次任务，30 份真实 plan.dxf 从磁盘重读全部通过结构检查，11 次拒绝保留失败证据。见 readback.log。没有将面积越界、偏差或换种子结果计为固定样板达标。并发耗时数百秒，未达到 10 秒。

下一步先读 desktop-concave_hole/1/seed-attempts.json 与拒绝报告，核对孔洞墙接触点的约束和共享环折叠，再处理弧形墙有效边和 C1200、D1800 面积偏差。保留单写到同步结束，换端先核对远端。G5 暂停，未发包。
