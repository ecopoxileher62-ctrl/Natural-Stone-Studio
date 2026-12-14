# G0 CURVE SUPPORT — WorkBuddy 独立复核

基线：PR #52，分支 `codex/g0-native-curves-01a272d5`，提交 `82998d2dceb34db73847952c036f9545bf1467c3`。
执行端：WorkBuddy（Windows），独立分支 `support/curve-support-20261214`。只写本目录与新署名日志，未动核心算法、阈值、样本或放行状态。

## 假设 / 固定样本 / 通过标准 / 停止条件

- 假设：#52 第二轮 corrected 样本的原生 CAD 实体未被替换，缝端按源曲线参数绑定，双计数与四岔门只受已报告的 bulge 10 号砖影响。
- 固定样本：`curves.zip` 45 成员，逐文件 SHA256 对照 `curve-members.json`；不修改、不重生成、不调阈值。
- 通过标准：45/45 哈希一致；10 项单测通过；独立接点脚本最大偏差 ≤1e-6 mm、弦差 ≤0.01 mm；回读面数=38、覆盖/重叠≈0、孔洞保留、原生实体不变、四岔/近四岔/交叉=0。
- 停止条件：首次复核限 30 分钟、单案 90 秒；不重复已有两轮生成试错；失败只定位与留证，不重跑求解。

## 已执行与结果

1. `audit_manifest.json`：45/45 文件 SHA256 全部匹配，缺 0、错 0。
2. `unittest test_native test_regions`：10/10 通过（Python 3.12 + ezdxf 1.4.5 锁定依赖）。
3. `verify_curve_contacts.py corrected`（输入为解压的 `work/corrected`）：接点 arc 22/bulge 21/hole 27/spline 22；最大接点偏差 3.183e-12 mm，最大采样弦差 0.009968 mm。
4. `audit_curves.py`（独立回读，见 `audit_result.json`）：
   - 原生实体全部保留且未改（arc=LINE×3+ARC×1；bulge=LWPOLYLINE×1；hole=LWPOLYLINE×1+CIRCLE×1；spline=LINE×3+SPLINE×1）。
   - 边界覆盖差 0 mm²；回读面数 4 例均 38/38；无悬线、无切割、无重叠（≤1e-9 mm²）；hole 例保留 1 个孔洞。
   - 四岔/近四岔/交叉全 0；最小缝间距 0.4388–0.4613 mm。
   - 双计数差异：arc 三块 7/8、bulge 一块 5/6、hole 与 spline 无差异。注意：这是两套计数法在微弯语义角上的口径差，报告 local_pass=false 的实质原因仍是 bulge 10 号砖 9/9。
5. `diagnose_stone10.py`（见 `stone10_diagnosis.json`）：定位 bulge 第二轮 10 号砖 9/9 根因。

## 10 号砖 9/9 根因（失败定位，不是修复）

10 号砖只有 **7 条真实边**：边界缝 2 条（源 handle `2F`，边 14 nodes[23,24]、边 15 nodes[24,8]）+ 内部缝 5 条（46/48/50/59/66，邻居砖 3/17/24/27/11）。但两套有效边计数都得到 **9**，因为源曲线 `2F`（凸度多段线）上的浅弯被语义角规则按 `WINDOW=140 mm / TURN=0.15°` 聚类成额外角点：

| 真实转折 xy (局部 mm) | 转角 | 弧长位置 | 落点缝 |
|---|---|---|---|
| (593.810161, 32.772182) | 0.141749° | 1376.270 mm | 边界 15 / 2F |
| (655.731269, 28.441555) | 0.141749° | 1438.343 mm | 边界 15 / 2F |

这两个微转角相邻仅 62.07 mm，各自低于 0.15° 但被分成两个独立语义角簇，把边界边 15 一段算作多块角；连同边界 14 上的 (859.761291, 16.348062) 与 (970.921747, 11.161753)，边界贡献 5 个语义角 + 内缝 4 个 = 9。共享缝本身在双计数上是一一对应，问题出在**源凸度多段线弧段的浅弯被角聚类切成多个语义角**，不是新增节点或虚假计数。

建议交给 Codex：在相邻共享缝联合选形时，评估同一源曲线区间内相邻浅弯角簇的合并/抑制，保持 A-field 1.0 与五风格算法不变。

## 独立回归用例（待 Codex 求解侧，已登记未执行）

`regression_cases.json` 给出 6 类边界的推荐固定样本：凹 L、内孔、混合 LINE+ARC+SPLINE、凸度多段线浅弯、椭圆弧、孔洞+凹边界复合。每类固定 seed 43、38 块、1170×570 mm 净板，复用现有输入与来源哈希；本端只登记，不生成、不放行。

## 未通过 / 限制

- bulge 10 号砖 9/9 仍未通过；本端只定位，未改几何、阈值或样本。
- arc 7/8、bulge 5/6 双计数口径差为附加观察，未纳入放行判断。
- 目标 CAD 回读已用本机 AutoCAD 2024 控制台完成；施工 DXF 实体、图层、颜色、闭合与编号证据见 `G0-FIVE-JUNCTIONS/large/A-120m2-seed23-autocad-readback.json`。
- 未跑正式 120 m²；未整合；未施工放行。

## 文件

- `audit_curves.py`、`diagnose_stone10.py`：独立复核脚本（只读）。
- `audit_result.json`、`stone10_diagnosis.json`：机器可读证据。
- `audit_manifest.json`、`unittest_result.txt`、`contacts_result.json`：哈希、单测、接点证据。
- `regression_cases.json`：独立回归用例登记。
