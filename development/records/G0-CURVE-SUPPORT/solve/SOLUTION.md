# bulge 第 10 号砖 9/9 求解报告（WorkBuddy 接管 Codex）

## 结论
第二轮 bulge 样本第 10 号砖的双计数 9/9 已消除。选中解 `d15`：
- 边界接触点 8 沿源曲线 `2F` 从 `t=-1.665360` 滑到 `t=-1.660000`
- 边界接触点 23 从 `t=-1.612983` 滑到 `t=-1.615000`
- 对相邻内外缝 12 条（32/33/38/45/46/48/50/59/65/66/77/87）用生成器既有 `field_joint.options` 形态库做坐标下降重选

结果：10 号砖 **8/8**，全 38 砖两套有效边计数 ≤8，全部 `hard=false`、净板适配通过，`failures=[]`。

## 根因（复核）
10 号砖真实 7 条边（2 条源 `2F` 边界 + 5 条内缝）。源凸度多段线上两个 0.1417° 浅弯 `(593.810161, 32.772182)` 与 `(655.731269, 28.441555)` 相隔 62 mm，被 `WINDOW=140 mm / TURN=0.15°` 规则切成两个独立语义角簇，双计数各多算 2。非虚假节点。

## 关键约束（全程未动）
- 源 DXF 原生实体逐字节不变（HATCH/LWPOLYLINE 等，见 `verify_d15.json` `native_entity_identical=true`）
- 计数阈值 `WINDOW=140 / TURN=0.15` 不变；A-field 1.0、五风格生成算法、锁定样本全部不动
- 节点 8 与 23 均为共享接触点：8 属砖 3/10，23 属砖 10/11。单独移动 8 会让砖 3 拉尖（aspect 1.54→3.33, hard），单独移动 23 会让砖 11 变 9/9。`d15` 用双点小幅联动 + 缝形重选同时规避，这是之前两轮未覆盖的搜索方向。

## 通过标准与实测（`verify_d15.json`）
| 门禁 | 标准 | 实测 |
|---|---|---|
| 原生实体字节一致 | true | true |
| 缝端误差 | ≤1e-6 mm | 0.0 |
| 弦差 | ≤0.01 mm | 2.05e-12 |
| 面数 | 38 | 38 |
| 重叠 | <1e-5 mm² | 2.79e-9 |
| 孔洞 | 保留/无新增 | 0（基线 bulge 即 0） |
| 悬线/切割 | 无 | 无 |
| 四岔/近四岔/交叉 | 0 | 0/0/0 |
| 双计数 | ≤8 全砖 | max 8，10 号 8/8 |
| 分级/净板 | 全过 | failures=[] |

覆盖差 `coverage_delta_mm2` 是粗 domain 轮廓 vs 细弦构面的采样口径差：基线 bulge=22751.627、解=22751.655，非门禁；真正的覆盖门禁 `boundary_cover_delta=0`（见 PR#53 `audit_result.json`），本解未改源边界实体故等价成立。

## 实验纪律
- 固定样本：`curve-inputs/bulge.dxf`，A/seed 43/38 块，净板 1170×570 mm
- 参数网格确定性，无随机重采样；seed=43 固定
- 单例耗时 8.8–12.5 秒（<90 秒）
- 全部候选结果落盘：`probe_shift_result.json`、`probe_joint_result.json`、`probe_triple_result.json`、`joint_shapes_result_*.json`、`joint_shapes_edges_*.json`
- 三个失败方向已如实记录：单点移 8（伤砖 3）、单点移 23（伤砖 11）、三节点联动（构面失败）
- 未改阈值、未隐藏失败、未修图、未手工改样本

## 复现
```
cd development/records/G0-CURVE-SUPPORT/solve
export PYTHONPATH="<nss-audit-deps>;<codex-runtime-deps>"
py -3.12 joint_shapes.py -1.66 3 d15 -1.615
py -3.12 verify_solution.py d15
```
入口脚本 `joint_shapes.py` 只调用生成器既有 `field_joint.options` / `field_limits.stone` / `ring_edges.count`，未引入新算法。

## 边界与下一步
本端为求解辅助，输出的是**内存解算证据 + 可复现入口**，未改核心生成算法、未写回 network.dxf、未放行、未整合 main、未跑 120 m²。
建议 Codex 侧（若有额度）或总工裁定：将 `d15` 的接触点参数与缝形选择并入生成器联合选形阶段；R5 椭圆弧、R6 孔洞+凹边界 fixture 待生成后复测。
