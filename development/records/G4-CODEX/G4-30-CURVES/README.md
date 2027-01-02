# G4-30 曲线外墙、窄孔、大小穿插与面积分配

Codex · Codex Desktop Windows · 01a28436-2ed9-7bc3-9884-557d52154e99 · 2026-12-27 · PR #103 · codex/g4-visual-1224 · 基线 6ce1f2f643a07be7872739386b267bf49766a975 · #95、#100。提交用 git log -1 -- development/records/G4-CODEX/G4-30-CURVES 定位。

用户要求优先修复 G4-29 三份失败输入，再改善面积等级与布局。不逐缝调整，不改门限和登记原图，G5 暂停，未打包。普通二维图和正式施工验收分开。详见[结果及 DXF](RESULTS.md)、[回读原始数据](audit.json)、[测试输出](tests.log)。

## 修复和限制

- 原凹边样板中，孔底距外墙仅 250 mm。原分区求解折叠，简单退回节点位移仍在原生孔弧 13 与内线 39 处交叉，见 trace.log。新分区先围绕窄圆孔布置成对站点，使相邻板从孔壁朝外分界，保留拓扑及墙接点，必要时沿整组位移退回。仅处理满足条件的单孔，其他情况沿用原入口。
- 凸度多段线与椭圆首轮分别有三块和一块超过有效边上限。按弧长预分配周边站点，将弧段分给多块石板，再用原分区提取与曲线绑定。未修改 CAD 轮廓或实际有效边计数。初版虽能围合，但面积比例仍有偏差。
- 在引导分区上按预计长边排序，按累积面积匹配注册比例，在同一布局中约束各档长度及总面积。移动共享节点后复核旋转支撑方向，孔洞区域再反馈面积残差。最终按实物等级、真实面积和连续旋转裁切复核。最大板限制边余量见表。大面积 C、D 矩形收窄求解过渡带。D1500 余量由上轮 12.3 增至 57.6 mm，仍有改进空间。
- 混排先交换相邻小板和中板目标，只在减少小板互邻时执行，再沿用原大板穿插。B 120㎡ 同一荒料种子 43，与 G4-29 mixed 比，P/S 共享边 89→87，S/S 65→60，邻接大板的小板数 61/96→61/95。面积偏差缩小，分缝偏差 96→93，大小板直接相邻未增加。C1200 面积回到区间，但分缝偏差 155→163，按用户要求暂停逐缝处理。
- 最终五份曲线样板固定种子 43，原输出从磁盘解码，逐实体核对边界、图层、宽度和编号，再由原生参数区间及回读分缝重建网络。五份无悬线、切边、无效环，覆盖对称差 0 mm²，孔洞数与源一致。未在外部 CAD 程序手工填充。单孔与双区域另按桌面原流程自动换到 44，双区域仍有面积偏差。
- C1800 固定 43 原有异常仍在，报告内石板 33 被拒。报告落盘后未退出，确认父进程属于本次 C1800 路径，终止最后一个静止的评分子进程，才结束该失败任务。未定位退出问题根因，未将此项计入通过。运行时间含并发负载和等待。

## 复现

同 G4-29 的 Windows Python 与 PYTHONPATH，OPENBLAS_NUM_THREADS=1。在同级空目录放本目录脚本，沿用 G4-29-MATRIX/extended.py 和 matrix.py 中的原始 CAD、设置与种子。运行下列命令。distribution 目录中另存的早期 bulge 和 ellipse 不是最终结果。first、hole2、radial、ranked、axes、group、support、feedback 和 trace 是迭代证据，保留其间的失败及比例越界。trace.py 仅供回放临时副本。

    python run.py final concave_hole bulge ellipse arc spline
    python run.py distribution mixed C1200 D1800
    python run.py cross C1500 C1800 D1200 D1500
    python run.py regression single_region_with_hole two_small_regions
    python recheck.py
    python audit.py
    python table.py

回归在仓库根运行 python -m pytest tests/application research/g2_chatgpt/test_arc_sites.py research/g2_chatgpt/test_reference_partition.py research/g2_chatgpt/test_shared_seam_runtime.py research/g2_chatgpt/test_planar_speed.py -q，69 通过，1 跳过，11 子测试通过，保留 NumPy 弃用警告。

最终补充，C1800 独立种子 44 回读 144 块，面积 33.83/50.81/15.36%，余量 53.9 mm，186 处分缝偏差。共 36 份 DXF 含阶段样本，均在磁盘重读并通过结构校验。下一步先复核 cross/C1800/1/failed-seeds/43-report.json 的 33 号板及失败后进程退出，再看双区域面积和混排直接邻接。Codex 单写至同步，接手先核对 PR 远端。
