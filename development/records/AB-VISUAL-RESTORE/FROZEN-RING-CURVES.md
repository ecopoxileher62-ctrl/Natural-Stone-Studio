# 冻结 A/B 加工缝缓弯与环起点回归

Codex / Codex Desktop Windows / AB-RING-CURVES-01a26cea。2026-12-13 北京时间，[Issue #6](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/issues/6)，[draft PR #43](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/pull/43)。codex/g0-pin-corners，基线 0aa7d02e0a7d45184cb09a4ac8f67310152315fd，main ae55448d3b9b62516a35b4a336c1e72f2ba959b4。G0 隔离验证。保留前批通过方案、冻结共缝、P05 历史档案及恢复包，未改软件安装包。最终提交及写入权状态见 Issue #6。

## 查看和复核

[实际 CAD 局部对照](ring-curves/verified/cad-context.png)从左至右为冻结线网、上批加工缝、本批加工缝，灰线为周边冻结原板。两组相邻小样来自 A-contact-fit 和 B-staggered。仅用于工程定位。

| 相邻样本 | 带编号校验 DXF | 单独加工线 DXF | 闭合子件 | 最长近直段，原方案 → 本批 |
|---|---|---|---:|---:|
| A P05/P09 | [A 校验图](ring-curves/verified/A-pair-check.dxf) | [A 加工线](ring-curves/verified/A-cuts-only.dxf) | 12 | 974.95 → 781.14 mm |
| B P41/P35 | [B 校验图](ring-curves/verified/B-pair-check.dxf) | [B 加工线](ring-curves/verified/B-cuts-only.dxf) | 10 | 1159.51 → 400.63 mm |

加工线可在独立层 NSS-加工分缝-试验 查看。表中最长近直段沿实际加工线图跨 T 节点累计绝对转向，以 5° 作比较口径，1°、10° 明细同存。这是诊断量，不是通长缝验收门。A 的 V 形尖折换为相切过渡，曲线离散点最大单次转向从 100.86° 减至 6.93°。此数只描述缝内折转，不能证明石块无尖楔。A P09 中央直线和 P05 的凹口、两版加工后大板被分碎的观感仍需处理。未把改进判为达到原图，也未要求用户重验旧图。

## 计数与实测

旧环切口会跨过凹转屏障，线性窗口的初始点也随 DXF 环起点变化。[独立计数实现](ring_edges.py)统一绕向，从真实凹转屏障开始分组，闭合处也遵守同一屏障。无凹转时从凸转样本最长间隔之后开始。沿用原量测的共线识别、140 mm 最大组跨度、0.15° 累计转向、5–8 有效边。未删改几何点，未按有利的计数结果选起点。

[原 31 件逐点双向回归](ring-curves/ring-regression.json)共 6512 种表示，角点位置与顺序均稳定。原 B P41-03、P49-01、P49-02、P35-01 分别为 5、8、8、8，旧 P09-02 同轮廓 8/9 反例统一为 8。旧版产品自身未替换计数器。

[最终整网叠加证据](ring-curves/verified/overlay-regression.json)用独立加工 DXF 覆盖冻结诊断 CAD，保留 M26 与 P49 原加工线。节点化仅限 1e-6 mm 校验副本。A 133 面、B 115 面完整覆盖，无四岔、悬线、重复缝。六块父板各自覆盖差均 <0.001 mm²。31 件在此次整网读回的新旧计数均在 5–8 内，全部满足连续旋转 1200×600、有效宽度与长宽比。新计数对调整后 8044 种双向起点表示角点一致。P05 六件最小有效宽度 220.3 mm，最大长宽比约 2.31。两份校验 DXF 直接读回验证冻结参考线 WKB 和编号坐标不变、关层恢复两块、逐件唯一编号、原共缝接触与邻接保持。限定每子件相对上批面积变化 ≤8% 是本试验的保护措施。

## 失败留存与接续

- [两遍独立缓弯](ring-curves/paired/)按余量先试中部切线过渡，再对未通过段试端部过渡。每段每遍最多一次，每版 30 秒。P05-02 装箱余量仅 5.42 mm，外扩失败。
- [内部三岔点联动](ring-curves/joint/)仅三处加工 T 点与一处面积补偿，每处一次，总限 20 秒。B 保留此结果。A 的 P09-06 出现 9 边，回退。
- [A 联动与局部过渡](ring-curves/balanced/)两组各一次、15 秒。P05 通过。P09-03 两段缓弯叠加超出 140 mm，拒绝。再按 T 点分摊过渡范围一次、10 秒，P09-04 超边，停止该方向。
- [叠加失败档案](ring-curves/preflight/)保留 P09-02 局部有效、整图旧计数报 9、新计数为 8 的差异。仅恢复该件涉及的第 4 号加工线（从零计），不靠更换读回次序消除报警。使用 [verified](ring-curves/verified/) 中的文件。没有重跑通用生成或正式 120 m²。

下一端先读 verified 和 P09 拒绝记录，研究 P09 的加工分区能否减少直贯路径和窄接触，停止在原三岔点反复调弧长。保持已通过的独立图层可回滚。尚未解决整图分切、真实角度与颈宽、级配、通长缝和视觉保真，软件全流程未验收。完整 A/B 技术门前禁止正式生成。

## 复现

使用前批同一份核验 0.8.6 源码加入 PYTHONPATH，Python 3.12、Shapely 2.1.2、NumPy 2.2.6、ezdxf 1.4.5、Pillow、SciPy。普通 Python 模式下从本目录运行只读回归，7 项实测通过。

```text
python -m unittest -v test_ring_curves test_frozen_pairs
```

完整复现仅在独立的全新输出区运行。脚本默认写本目录 ring-curves，保留 Git 已归档目录，在临时副本中为输出留空。旧读回阻断为预期证据，最后一步恢复旧缝后再次独立校验 A，复用一致的 B 文件。两批环回归每次限 45 秒。

```text
python audit_fixed_rings.py
python curve_machining.py
python curve_junctions.py
python compare_curves.py ring-curves/joint
python balance_curves.py
python finish_paired_curves.py
python check_curved_overlay.py
python restore_legacy_cut.py
python compare_curves.py ring-curves/verified
```
