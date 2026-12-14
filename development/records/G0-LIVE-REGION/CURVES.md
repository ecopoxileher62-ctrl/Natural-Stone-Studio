# G0 原生曲线边界交接

基于 #51 f4202d228d4803672b1cbd5f2f671d79b3f5879a，试验前登记见 [Issue #6](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/issues/6#issuecomment-7689585021)。沿用 #49 用户已验收的 ABCDE 和 visual/a-field-1.0。曲线试验只覆盖 A。独立命令入口 curve_trial.py，保留 #51 原入口。

## 输入与精度

仅接受毫米 DXF 模型空间，XY 平面、正 Z 法向、单一闭合外圈及可选内孔。文件只放轮廓。支持乱序或反向的 LINE、ARC、CIRCLE、ELLIPSE、SPLINE、无宽度二维 POLYLINE/LWPOLYLINE（含凸度）。样条按 ezdxf 构造，正权有理 B 样条按齐次坐标插结分段。端点容差 1e-7 mm，拒绝开口、分支及不支持的实体。不承诺 DWG、块参照、三维、多个离散外圈、所有样条方言或任意极窄细节可生成。拟合点样条须在目标 CAD 另核插值。

原实体保留在 network.dxf 的 0A-景观主线，OF-填充 为内缝。初分区弦差目标 6 mm，用于定位，拓扑受分区分辨率限制。绑定源实体和参数区间后在曲线上计算缝端，区间需覆盖全域。验算和选形用 0.01 mm 弦差控制，圆弧及椭圆用二阶导数界，样条用 Bézier 控制凸包。geometry.json 记录局部坐标和原点。回读核对实体标签、缝端、闭合及孔洞。覆盖面积差基于回读后同一细分轮廓。不能据此宣称解析面积零误差或已完成目标 CAD 验收。

## 复核与停止

使用仓库锁定环境。在本目录解压 curves.zip，按 curve-members.json 校验 SHA256。curve-inputs 为输入，curves 为第一轮，corrected 为第二轮，含原始报告、DXF、数据、预览和日志。

```sh
python -m unittest test_native test_regions
python verify_curve_contacts.py corrected
```

需要复现时，单例命令为 `python curve_trial.py curve-inputs/arc.dxf A 43 38 fresh --net 1170 570`。目录必须不存在，单例上限 90 秒。整组命令 `python curve_fixtures.py fresh-group`，查看各例退出码及 local_pass。退出 2 保留失败，严禁以存在 DXF 判断通过。

|固定例|第一轮|第二轮|接点数|
|---|---|---|---|
|线弧|2 块超边|通过|22|
|样条|通过|通过|22|
|凸度多段线|4 块超边|砖 10 双计数均 9，未过|21|
|圆孔|1 处近四岔|通过|27|

第一轮选形使用粗边，回填曲线后部分轮廓计数增加，圆孔缝端受粗边约束。第二轮直接用细分墙线评分，过近的接点在相邻源参数区间内移动。四例 152 面，回读覆盖差均 0 mm²，四岔、近四岔、交叉均 0，净板通过。独立脚本用输入实体求值并检查实际缝端，最大偏差 3.184e-12 mm 以下。各区间采样 257 点，弦差实测最大 0.009969 mm 以下。10 项单测通过。两轮已到停止条件，整体 3/4，禁止施工放行。

## 后续分工

WorkBuddy 只做独立复核和失败定位。先读最新分工及 Issue #6，单独分支，仅写 development/records/G0-CURVE-SUPPORT/ 和新署名日志。核对哈希、回读原生曲线、孔洞和缝端，若已有目标 CAD 则实测叠合并记录版本，否则注明未测。定位凸度例 10 号砖两套计数的转折位置和相邻共享缝，给出可复现证据，禁止更改几何、阈值、锁定样本或放行结论。限 30 分钟，单例 90 秒，优先复用。Codex 后续评估相邻共享缝联合选形，再按新假设登记。GPT 负责 G1。不得直接整合或运行正式 120 m²。
