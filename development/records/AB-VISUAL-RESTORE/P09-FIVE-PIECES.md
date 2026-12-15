# A P09 五件分区与相邻小样

Codex / Codex Desktop Windows / AB-P09-PARTITION-01a26cea，2026-12-13 北京时间。[Issue #6](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/issues/6) / [PR #43](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/pull/43)，codex/g0-pin-corners。基线 746573ca2e67fbfb5389da0bd0549d492cd7ed28，main ae55448d3b9b62516a35b4a336c1e72f2ba959b4。G0 隔离试验，未改产品和冻结材料。提交及写入权交接见 Issue #6。

[实际 CAD 对照](p09-repartition/P09-comparison.png)按同一比例展示冻结原板、原六件、修订五件，灰线为周边实际石块和保留的 P05 加工缝。[带编号校验 DXF](p09-repartition/A-pair-check.dxf)保留原轮廓和 P05 的六件、原编号及七段加工线。[仅 P09 新加工线](p09-repartition/P09-cuts-only.dxf)应替换旧 P09 加工线，不能与旧 P09 层重复叠放。[五件量测和邻接表](p09-repartition/P09-pieces.csv)用 R01–R05 后缀区分旧件。旧方案仍在 [上一批目录](ring-curves/verified/)。

| P09 量测 | 上批 | 本批 |
|---|---:|---:|
| 子件数 | 6 | 5 |
| 加工缝总长 mm | 3224.54 | 2934.37 |
| 沿加工线跨节点累计转向 ≤5° 的最长近直段 mm | 781.14 | 540.77 |
| 同量测 1° / 10° mm | 781.14 / 781.14 | 499.18 / 571.66 |

原贯穿中部的纵缝已拆开。面积 1.054799 m² 的原板完整保留，现有五件约 0.175–0.273 m²。依据原外沿转折分配五段轮廓，以三个新节点连接五个端部。弯幅参考 P05/P09 实际共缝上五段弧的弦偏距。保留各端点，在内侧连接段使用切向过渡，原五件初稿局部约 41.17° 转向降至 1.04°。最小新交角约 52.29°。转向和交角仅作诊断，不能代替尖楔、通长缝及视觉门。对照图仍可见直段和中央放射状布局，不能据此宣称整体保真。

## 实测与边界

[最终回读](p09-repartition/verified.json)包含来源与输出哈希、几何、两套边数和每条加工缝的双归属。成对校验图关加工层为两板，开层 11 面各有唯一编号。原参考线逐段坐标、P05 几何与编号不变，P05/P09 共缝长 1020.326 mm。向冻结 A 整网叠加 M26 和此相邻小样，仅在校验副本按 1e-6 mm 节点化。整图 132 个闭合面、无四岔、无悬线、覆盖完整。三块父板覆盖差各 <0.001 mm²。A 的 15 个加工件共 4482 种双向环起点表示，稳定计数角点一致。B 未修改，复用已验报告并核对校验图与独立加工层哈希。未运行新铺装或正式 120 m² 生成。

五件均过 1200×600 mm 连续旋转装箱、有效宽度和长宽比。新计数 8/8/8/7/8，旧整图读回 8/8/8/8/8，均在 5–8 内。R05 包络宽 597.64 mm，短向总余量 2.36 mm，未包含实际加工损耗。未放行下料。尚欠整图分切、尺寸余量、颈宽、尖楔、通长缝、级配、视觉和软件实操验证。

## 试验上限与失败记录

- [初筛](p09-repartition/search.json)外沿 29 组有效转向。初始 12 个分区端件偏细，按实际宽度预算重分配内部空间。后续 88 个实测中 75 个过局部几何门，另 13 个装箱失败。限 6000 个局部面、100 个完整候选或 60 秒。
- [失败摘要](p09-repartition/rejections.json)保留四岔落点 (5646.232349, 613.093127)。原局部图缺少第三邻板，整图淘汰。随后两组 [曲线方案](p09-repartition/curves.json)及[撤回曲段对照](p09-repartition/restored.json)仍在原 CAD 起点 (6610.262128, 1425.542658) 报 9 边，排除单纯弯幅原因。整图最多 6 组，未继续调旧节点。
- [兼容筛选](p09-repartition/compatible.json)用七个原网节点提前检查外沿各段分组。枚举 4361 个外沿区间，按弧长排序取 1200 组，6 组整图回读均过。上限 20000 个区间、1200 个分区、6 次整图或 60 秒。端点预估不参与最终计数，最终两套检查均针对实际几何。
- [固定端点曲线](p09-repartition/shoulders.json)和[相切连接](p09-repartition/tangent.json)各一次，上限分别 15、10 秒。[初稿回读](p09-repartition/first-readback/)仅作比较。交付候选使用上方目录根部文件。

## 下一端

在本目录沿用 0.8.6 已核验源码及 Python 3.12、Shapely 2.1.2、NumPy 2.2.6、ezdxf 1.4.5、Pillow、SciPy。已运行原 7 项回归和新增 3 项回归，含四岔旧例及漏缝反例。只读复核使用以下命令。

```text
python -m unittest -v test_p09
```

按 R05 的 2.36 mm 短向总余量先核验真实加工损耗与余量模型，再由当前固定件扩至相邻板的尺寸、咬合和加工线检查。不要复跑通用生成或反复移动同一三岔点。完整 A/B 硬门通过后才做正式 120 m²。

若需重建，使用不含 p09-repartition 输出目录的临时副本，普通 Python 模式启用断言。可直接复用现有候选和校验证据。第一步要求新目录。中间首稿仅归档，命令重建最终版本。

```text
python p09_sectors.py
python p09_curves.py
python p09_restore.py
python p09_compatible.py
python p09_shoulders.py
python p09_tangent.py
python export_p09.py
python p09_table.py
python plot_p09.py
```
