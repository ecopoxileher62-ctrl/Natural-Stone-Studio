# A · P09 错位咬合视觉小样

2026-12-14 Codex · Codex Desktop Windows · AB-P09-BRIDGE-01a26cea · AB-P09-BRIDGE · Issue #6 / PR #43 · codex/g0-pin-corners · 基线 b0cef0f45a9ee63af2b46259447ea14b443e09e6。登记见 #6 的 7683904372、7683965376、7683984171，远端核实后在同一 Issue 释放。

用户要求先看优化小样，确认后再推进。**等待视觉确认，暂停后续开发与正式 120 m²。** 仅适用于固定 A 邻区，未替换历史源码、产品和冻结基线。

[离线对照](p09-bridge/compare.html)内嵌当前原始 A、上次用户看到的扇形版、新版及冻结邻区和局部。另有[完整邻区](p09-bridge/sample.png)、[近景](p09-bridge/close.png)、[五件](p09-bridge/detail.png)。依据实际 CAD 共缝绘制。保留 P05、共缝和编号。背景含前批 M26。

## 构造与验证

- 原双 Y 最佳预估落点即使只保留中间砖的两个外弧，试算净板已差 3.76 mm。1377 个预筛未同时满足宽度和长宽比。详见 bridge.json。
- 改为一块较大砖跨接，按冻结外圈转角筛选弧段，三处接缝沿主缝交错。600 个预筛、12 组精查，初稿 R03 旧计数 9、循环计数 8。首组构造连续切线。首次相似变换导致 R04、R05 多计凸转，按实际弧长共享 140 mm 窗口修复。原点和阈值未改。见 flow.json、rejected-scaled.json、joined.json。最长 5° 近直段 569 mm，比上版 512 mm 长，上方斜缝仍显直。
- [回读](p09-bridge/verified.json)通过 11 个邻区编号、A 整网 132 面、五件有效边两种计数 5–8 和尺寸检查。三份 DXF 分别为邻区、独立加工缝、试算毛板。1200×600 mm 每侧扣 15 mm 仅为历史测试条件，新五件最小剩余 8.88 mm，保留的 P05-02 仍超限。厂家输入未知，整图施工未放行。两项新测试通过，含离线页五份图片逐字节核对。未作浏览器跨端验收。

沿用 P09-LOSS.md 环境。只读运行 python -m unittest test_p09_bridge。若需重建，在不含 p09-bridge 输出目录的临时副本中按下列顺序执行。首次失败投影仅作档案。

```text
python p09_bridge.py
python p09_flow.py
python p09_tangent_flow.py --create
python plot_p09_bridge.py
```

下一步先读取用户对本批视觉小样的意见。通过后再推进施工限制，不通过则按明确反馈修改固定小样。
