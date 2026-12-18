# UI-04 曲线边界导出（Issue #97）

用户实机反馈：v0.2.1-trial 生成铺装后点导出，状态栏报「导出失败：当前编号导出支持闭合直边轻量多段线。曲线和其他实体仅供预览。」

## 根因

`planar.export_plan()` 遍历原图全部 modelspace 实体，要求每一条都是「闭合、无弧、零标高、法向 (0,0,1) 的 LWPOLYLINE」，否则直接抛错。于是任何带圆弧、凸度多段线、圆、样条或旧式 POLYLINE 的工程图都导不出。

引擎侧早已支持这些实体：`native.collect` 接受 LINE/ARC/CIRCLE/ELLIPSE/SPLINE/POLYLINE/LWPOLYLINE，生成与分缝不受影响，**只有导出侧落后**。

## 改法

| 位置 | 改前 | 改后 |
|---|---|---|
| `planar.export_plan()` 边界来源 | 原图全部实体，且必须是闭合直边 LWPOLYLINE | 只取生成时实际使用的那批源实体（按 handle），原样复制到 `0A-景观主线` 图层，圆弧仍是圆弧、凸度仍是凸度、圆仍是圆 |
| 审计用的边界 | 导出文件的直线顶点 | 引擎报告的精细边界路径（`inspect()` 的 `paths`，0.01 mm 展平），按 0.05 mm 容差拼成闭环 |
| 曲线判定 | 无 | `_has_curves()` 识别 LWPOLYLINE 凸度/宽度、POLYLINE 非 2D 或带凸度、ARC/CIRCLE/ELLIPSE/SPLINE |
| 直边图纸 | 严格判定，任何不一致都拒绝导出 | 不变：仍按原来的严格口径拒绝导出 |
| 曲线图纸 | — | 面积差、丁字接点未闭合间隙、分缝闭合区域数差异作为**提醒**写入导出报告，不阻断导出；结构性错误（区域数量、编号数量、实体数量、回读几何、石材重叠、编号与围合不匹配）仍然拒绝导出 |
| 界面 | 导出后只显示偏差数量 | 导出后把报告里的提醒一并显示（最多三条） |

## 真实生成与导出实测

三个登记的 G0 曲线样例，用**真实引擎**生成后导出（不是手工造的数据）：

| 样例 | 源图实体 | 生成 | 导出 | 边界图层内容 | 报告提醒 |
|---|---|---|---|---|---|
| arc | LINE×3 + ARC×1 | 38 块 / 0 偏差 / 20 s | 成功 | LINE×3 + ARC×1 | 无 |
| bulge | LWPOLYLINE×1（含凸度） | 39 块 / 1 偏差 / 24 s | 成功 | LWPOLYLINE×1（凸度保留） | 1 处未解析共享缝；分缝闭合 35 区 vs 39 块（丁字接点）；未闭合间隙 1304.3 mm |
| hole | LWPOLYLINE×1 + CIRCLE×1 | 39 块 / 0 偏差 / 18 s | 成功 | LWPOLYLINE×1 + CIRCLE×1 | 分缝闭合 37 区 vs 39 块（丁字接点）；未闭合间隙 610.2 mm |

提醒的性质已量化：孔洞案例铺装与边界差值 144.2 mm²、容差 129.1 mm²，来源是圆弧离散（每 mm 边界 0.02 mm²），不是铺装缺口；分缝未闭合间隙是**丁字接点**——一块石材的角点落在另一块石材的边中间，缝网本身在这种接点处度数不为偶数，`polygonize` 只能报成 dangling。石材本身互不重叠（重叠 0.0000 mm²），编号与围合一一对应。

## 验证

1. `python -m unittest discover -s tests/application -t .` → **30 项 OK（skipped=1）**，含新增 `tests/application/test_curved_export.py` 5 项。
2. 新测试用登记的曲线样例与**真实引擎产出的布局**（已存为 `tests/application/fixtures/curved/*.json`）验证：三个样例都能导出；圆弧的半径/圆心/起始角与原图一致；凸度多段线导出后仍带弧段；孔洞的 CIRCLE 实体保留；多出一个无关区域时按结构错误拒绝导出。
3. 0.2.2 正式包内用**包自带解释器**重跑三个曲线样例导出：全部成功，边界图层内容与上表一致。
4. 直边回归：`tests/application` 原有 25 项全部保持通过，没有放宽直边口径。

## 边界

- 导出仍然只是二维设计试用文件；施工放行、加工编号层、大样、统计属 G5，本次未触及。
- 曲线的"丁字接点"提醒来自冻结引擎的缝网拓扑，本次只如实报告，没有改引擎。
- 引擎本身不接受带标注文字（TEXT/DIM）的图纸（生成阶段即拒绝），导出沿用同一约束。

## 交付物（Release v0.2.2-trial）

| 文件 | 大小（字节） | SHA-256 |
|---|---|---|
| `Natural-Stone-Studio-0.2.2-trial.zip`（完整包，解压即用） | 212462475 | `efcf0e30f0c713d0d33de6ece5ef4c34db8608780155b6111b874c86d11dd03b` |
| `UI04-curved-export-patch.zip`（给 0.2.0 / 0.2.1 已装用户的补丁） | 14432 | `e5bf57ba4cad62cdc050d21f7956f032ec05a9f7d87d4d96caaa3cd12386a8e6` |

获取位置：仓库 Release `v0.2.2-trial`（https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/tag/v0.2.2-trial）。关联源码 commit `73fd272`（PR #98 合并提交，标签已指向该提交），分支 `workbuddy/fix-curved-export-20261218`，Issue #97。

补丁包只含 `repo/application/nss_app/services/planar.py` 与 `repo/application/nss_app/ui/workbench.py` 两个文件（已含 #88 导入修复与 #91 导出解锁），解压到「启动软件.vbs」所在文件夹并覆盖同名文件即可。

实测日志见 `curve-export.log`。
