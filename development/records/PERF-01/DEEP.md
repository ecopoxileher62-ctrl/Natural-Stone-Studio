# PERF-01 深度优化 · Windows 试用版 0.2.4

2026-12-18 · Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · #95 Draft PR #96 · chatgpt/perf01-baseline-instrumentation。基线 d1afff3，源码 51e794f463e6bf91e7303132b0d1c5bec221774d。用户要求保留原效果、质量门和 WorkBuddy 0.2.2 曲线导出。已验证 v0.2.2-trial 是当前提交的祖先，项目维持 UI-04 导出及原有警告。下载位置、大小和 SHA-256 见 deep-release.json。

## 同机同输入

沿用 WINDOWS.md 计时条件，A43，120㎡，1200×600 mm，0 mm。点击到实际 Qt 完整绘制。未预载旧结果。deep0 合并候选轮廓测量和并行原始共享缝测量，46.65 秒。deep1 并行首批石材检查，按完整有序 WKB 复用同请求测量值，36.18 秒。deep2 复用转角和分缝曲率，36.18 秒。最终版按两侧石材依赖调度，不再等待整批完成。全部保持 52128 次分配评分、1800 次交点评分。

|环节|上一版 r2|本版 deep4|
|---|---:|---:|
|区域划分|6.22|6.39|
|分缝分配|27.13|11.83|
|交点选择|7.85|1.28|
|共享缝协调|12.12|4.04|
|点击至完整绘制|64.74|32.77|

deep3、deep4、deep5 分别 32.67、32.77、37.00 秒，第三次与构建部分重叠。deep4 主计算进程峰值工作集 200343552 字节，CPU 25.16 秒，另计 8 个进程评分 CPU 合计 60.61 秒。峰值未包含子进程。最终独立包 deep-package 32.86 秒，另用 1.56 秒导出。10 秒未达标，下一步分析分缝候选评分与分区的逐点几何运算和进程间传输。

## 导出与回归

运行包内 benchmark_perf01.py，参数依次为独立输出目录、输入文件，曲线样例追加 1170 570。使用 input.dxf、application/fixtures/two_small_regions.dxf 及 G0-CURVE-SUPPORT/work/curve-inputs 下的 arc、bulge、hole。首次用包内 compare_deep.py 找不到开发专用曲线对照数据，改在仓库执行 python application/compare_deep.py development/records/PERF-01，见 deep-results.json。120㎡ 与双区域逐字节比对 layout，并比对原生几何、检查报告、DXF 图元与编号。120㎡ 发布包截图和原版文件 SHA-256 相同。全部曲线结果与 WorkBuddy 登记的实际生成数据相等，原生 ARC、凸度多段线及 CIRCLE 孔洞保留。各 deep-* 子目录含实际工程、样板与 plan.dxf。

120㎡ 仍有 7 处分缝偏差。圆弧 38 块无警告。凸度样例 39 块有 1 处分缝偏差，回读围合 35 个区域。带孔样例 39 块回读围合 37 个区域。保留原有丁字接点警告，相关文件仅供设计核对，不作施工放行。双区域 76 块 9.69 秒，不能替代 120㎡ 验收。未重新验收其他风格。
