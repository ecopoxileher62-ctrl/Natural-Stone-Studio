# P05 修复与冻结 A/B 相邻加工缝试验

Codex · Codex Desktop Windows · AB-P05-NEIGHBOUR-01a26cea · 2026-12-13 北京时间。Issue #6 / draft PR #43，codex/g0-pin-corners，基线 fb6c7f45622469b79e0d74c2050fd0ecd1688d06，main ae55448d3b9b62516a35b4a336c1e72f2ba959b4。G0 隔离小样。未更改冻结来源、原共缝、旧加工层、产品和计数器。最终提交及写入权交接见 [Issue #6](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/issues/6)。

## 结果与限制

[CAD 关缝、开缝、标红编号对照](machining-neighbours/adjacent-cad.png)来自同一份派生校验 CAD。左列为原线网，中列等线宽显示新增加工缝，右列标红加工缝并标子件号。只用于定位局部问题。开启后 A 的 V 形凹口、狭长尖端和 B 的长直缝显眼，大板被明显切碎。A 两板原共缝中两段接触仅 19.63、37.49 mm，未形成四岔仍有近交点风险。视觉保真尚未通过。未请求用户验收。

|相邻原板|关加工层 / 开启后闭合编号|保留原共缝|新增加工缝|相对两板原线总长增幅|
|---|---:|---:|---:|---:|
|[A P05、P09](machining-neighbours/A-pair-check.dxf)|2 / 12|1020.33 mm|6405.95 mm|89.25%|
|[B P41、P35](machining-neighbours/B-pair-check.dxf)|2 / 10|627.96 mm|4505.37 mm|70.45%|

P05 只更换原第 5 条加工缝。将宽 107.84 mm、长宽比 3.46 的失败件与直接邻件合并，用弦与目标面积的差反算折点。保留前四件和原外沿。第 7 个候选通过，6/6 可旋转放入 1200×600 mm、宽 ≥200 mm、长宽比 ≤2.6，整网读回边数 6/7/7/8/7/8。新两件宽 231.64、206.97 mm，长宽比 1.63、2.45。分切缝总长从失败样本的 2878.05 增至 3191.58 mm。[独立 P05 加工层](machining-neighbours/A-P05-overlay.dxf)及[替换记录](machining-neighbours/P05.json)按原毫米坐标保存。编号后缀仅表示加工件序号。

P09、P35 分别为 P05、P41 共缝最长邻板。仅各运行一次历史分切小样算法，90、1200 次。P35 原第 5 件宽 197.84 mm，按面积移动末缝外端一次达到 208.00 mm。P09 初版 02 号在局部和整网的同一轮廓分别为 8 和 9 边。两缝联动把一段弧分给 04 号，第 5 组在局部、整网与小样 DXF 读回均符合。只能使用 [A P09 修订层](machining-neighbours/A-P09-revised-overlay.dxf) 和 [B P35 层](machining-neighbours/B-P35-overlay.dxf)，A-P09-rejected.dxf 只保留失败证据。M26、P41、P49 沿用 [原分切档案](machining-probe/) 的线和件，校验源 DXF、加工 DXF 哈希并逐条比对 WKB。

[整网与小样读回](machining-neighbours/readback.json)将三块/版的加工线与原整网叠加，只在校验副本以 1e-6 mm 网格节点化。A、B 从 120、103 面分别变成 133、115 面，未覆盖、四岔、悬线为零。六块父板各自覆盖差 <0.001 mm²。31 件在这次局部与整网读回均满足原料、宽度、长宽比和边数。两份 pair-check.dxf 已显式节点化，独立读回无需网格，逐面核验唯一编号、共缝双归属、无重复缝及关层恢复两板。单独 overlay 文件仍需要检查程序节点化，不能当独立施工图。校验图层为 NSS-原轮廓-校验、NSS-加工分缝-试验、NSS-加工编号-试验。

**仍有阻断。** [循环起点诊断](machining-neighbours/ring-start.json)固定 31 个整网面，逐顶点循环改变起点，每面一轮，总上限 30 秒。P05 六件全程在 5–8 内。B 的 P41-03 可计 4，P49-01、P49-02、P35-01 可计 9。复现方法为对 readback.json 中对应 WKB 的外环去掉重复闭点，按 example_start_indices 循环移位并重闭合。维持既有通过方案，不挑有利起点、不改阈值。其他原板未做全域分切，颈宽、尖楔、通长缝、级配、完整出图和实际软件工作流未放行。未新跑正式 120 m²。

## 下一端

先用保存的四个 B 环和 P09 原 8/9 反例定位跨环分组与凹转屏障，保留原始判定对照。然后约束加工缝连续直段、短接触和尖口，比较同一邻区新旧线长、闭合与可见变化。不得通过隐藏实际加工缝代替保真。只在 A/B 整体技术门通过后跑正式样板。

使用已核验的 0.8.6 源码目录加入 PYTHONPATH，Python 3.12、Shapely 2.1.2、NumPy 2.2.6、ezdxf 1.4.5、SciPy、Pillow。先在本目录只读复核已有成果，无须重复搜索。

```text
python test_frozen_pairs.py -v
```

如需复现，使用全新目录，普通 Python 模式启用断言。首步禁止覆盖旧目录。文件哈希同时记录 LF、CRLF 以兼容不同 Git 检出。DXF 写出时间及 GUID 会变化，按几何比对。

```text
python resolve_p05.py <new>
python probe_adjacent.py <new>
python resolve_p35.py <new>
python resolve_p09.py <new>
python check_neighbours.py <new>
python audit_ring_starts.py <new>
python draw_neighbours.py <new>
```

[失败摘要](machining-neighbours/rejected.json)与 [候选构造](rejected_local_options.py)不参与复现。P05 直缝在 25 秒预算内记录 1005 个候选，最佳仍为 5/11，折缝上限 1800 组或 25 秒。P09 两次单缝共 60、24 个外沿点失败，联动上限 24 组或 15 秒。P35 末缝上限 6 组或 8 秒。校验脚本保留 0.8.6 实测值和失败结果。
