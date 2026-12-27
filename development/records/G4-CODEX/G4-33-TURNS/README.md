# G4-33 共享缝曲线测量

Codex · Windows Desktop · PR #103 · #95、#100 · 基线 c5de504。G5 暂停，不发包。

C 120㎡，1800×1200，种子 43，沿用 G4-29-MATRIX/B43.dxf 和 G4-32-PERF/fixed/C1800。Python 3.12.10，NumPy 2.2.6，Shapely 2.1.2。沿用 G4-28 的 PYTHONPATH，OPENBLAS_NUM_THREADS=1。计时为桌面服务生成至布局及含 DXF 导出总时间，不含 UI 绘制。

planar_speed.py 保留冻结实现的点积顺序、标量 acos、半径和折点规则。曲率与假折点共用同一份线段长度、方向和转角。直段判断只在参考方向刚好来自前一段时复用该角度，累计直段仍对照起始方向。抖动检测复用曲率统计。进程内按完整双精度有序坐标缓存，整缝结果另含全部阈值和风格，限制 512 项并复制返回。无候选、采样、质量门或冻结文件改动。

复现时在同级新目录复制脚本，执行 python check.py、python run.py isolated C1800。compare.py 对照同一基线及已归档各轮，核对完整布局及几何含候选历史，排除中间文件 input_sha256。audit.py 回读 DXF 重建面。probes.log 为 387 条缝与冻结实现对照以及修改坐标、规则、风格、返回值及退化线段测试。微测热缓存仅验证复用，不作为整图速度。turns 只共享方向角与测量，reuse 增加直段与抖动统计复用，前两次与其他任务有部分重叠。isolated 在回归完成后独立运行。

回归命令沿用 G4-32 的应用测试和 worker_corner、arc_sites、reference_partition、shared_seam_runtime、planar_speed 五组专项，见 tests.log。未覆盖其他风格、荒料和大图。未作施工放行。下一步对照 G4-32/baseline/input.json 分析整板有效边及轮廓重建成本，保留全量候选验证。

G4-33 C43 复用转角及曲线测量，生成 64.016 → 53.453 → 47.094 秒，独立复测 42.875 秒，含导出 43.203 秒。共享缝 25.969 秒，窄缝 8.969 秒。布局及选择记录一致，DXF 144 面围合差 0，176 处既有偏差。未达 10 秒，G5 暂停。 回归 71 通过、1 跳过、11 子测通过。
