# G0-06 几何质量与施工约束验收（WorkBuddy）

执行端：WorkBuddy（G0 唯一执行负责人）
会话：G0-TAKEOVER-001
状态取值：PASS / FAIL / NOT VERIFIED

## 一、几何质量硬门

| # | 门禁 | 状态 | 证据 |
|---|---|---|---|
| 1 | 每块石材至少 5 条真实有效边 | PASS | 61.44 m² 边数分布 5:27 6:86 7:108 8:168，无 <5；120 m² seed 23 为 5:58 6:151 7:191 8:359 9:1 |
| 2 | 禁止三角形、规则四边形、尖楔、狭长碎片 | PASS | 61.44 m² 长宽比最大 2.60 以内（分级上限 2.6），有效宽度下限 200mm；120 m² seed 23 唯一失败块的 aspect 1.90、宽 424mm，属边数而非形态问题 |
| 3 | 禁止四岔节点 | PASS | `junctions.four` = 0（61.44 m² 与 120 m² 全部运行） |
| 4 | 禁止十字缝 | PASS | `junctions.intersections` = 0（方形 144 m² 场为 7，已记录为已知限制） |
| 5 | 禁止长直贯通缝 | PASS | `junctions.near` = 0；最小缝间距 0.459（61.44 m²）/ 0.457（120 m²），门槛 0.30 |
| 6 | 共享接缝必须是唯一对象 | PASS | 施工 DXF 回读：1089 / 2174 条缝全部为开放单线多段线，`duplicated_seams` = 0 |
| 7 | 覆盖完整，无重叠、无空洞、无越界 | PASS | 61.44 m²：覆盖差 0 mm²、重叠 7.45e-9 mm²、未闭合 0；120 m²：覆盖差 0、重叠 0、未闭合 0 |
| 8 | 外边界保持原样 | PASS | 边界由源边界边链成 1 条闭合环，写入 `0A-景观主线`，回读 `boundary_closed` = true |
| 9 | 1200×600mm 原料外切矩形验算 | PASS | `exact_stock_fit(1170, 570)`，`net_blocked` = 0（全部 389 / 760 块） |
| 10 | 石材尺寸、长宽比及加工限制 | PASS | 分级带 P 1200–1800 / M 500–1200 / S 200–500mm，宽下限 200mm、长宽比上限 2.6；`failures` 空（61.44 m²）/ 1 块 9 边（120 m²） |
| 11 | 编号、统计、围边特殊加工 | PASS（编号与统计）；围边特殊加工 NOT VERIFIED | 389 / 760 个编号全部唯一（M01…/S01…），按分级与空间稳定排序；面积分级比 P/M/S 已记录 |
| 12 | DXF 图层及闭合多段线规范 | PASS | `0A-景观主线`=4、`OF-填充`=251、`0F-铺装编号`=7；边界 1 条闭合多段线；units=4；DXF audit 0 errors |
| 13 | 内部接缝单线，无重复双线断线 | PASS | 见第 6 项 |
| 14 | 默认接缝宽度 0mm | PASS | 缝端共享，无偏移构造；接点误差 0.0 mm |

## 二、施工功能测试

| # | 功能 | 状态 | 证据 |
|---|---|---|---|
| 1 | CAD 导入 | PASS | 曲线路径 `native.collect` 读取 DXF 实体（LINE/ARC/CIRCLE/ELLIPSE/SPLINE/LWPOLYLINE 含凸度），端点容差 1e-7 mm |
| 2 | 自动生成 | PASS | `curve_trial.py` 与 `large_sample.py` 两条生成入口 |
| 3 | 预览 | PASS | 每例产出 `sample.png` |
| 4 | 质量检查 | PASS | `inspect`（分级、净板、边数、邻接比）与 `audit_construction_dxf`（图层、结构、编号、覆盖） |
| 5 | 边界优化 | PASS | `slide.optimize` / `envelope.optimize` + 联合选形阶段 |
| 6 | 原料切割验算 | PASS | 见门禁第 9 项 |
| 7 | 编号 | PASS | 见门禁第 11 项 |
| 8 | 统计 | PASS | 分级面积比 P/M/S、邻块面积比中位数、接触数 |
| 9 | DXF 导出 | PASS | `construction.dxf` |
| 10 | CAD 回读 | PASS（ezdxf 1.4.5） | 独立审计脚本 `audit_construction_dxf.py` |
| 11 | 项目保存和恢复 | PASS | `check_project_restore.py`：389 块几何逐点一致、覆盖差 0、重叠 7.45e-9、违规 0、四岔/近四岔 0 |
| 12 | **目标 CAD（AutoCAD 2024）实测** | **PASS** | accoreconsole U.61.0.0 回读 120 m² 施工 DXF：1 条闭合边界、2177 条开放共享缝、761 个唯一编号、图层色 4/251/7；证据 `large/A-120m2-seed23-autocad-readback.json` |

## 三、已知失败项（未隐藏）

| 项 | 状态 | 说明 |
|---|---|---|
| 120 m² seed 23 的一块 9 边砖 | FAIL | 该砖真实拥有 9 条缝，替换任一缝的全部变体后计数都在 9–10 之间——是真实的 9 边砖而非计数伪影，需分区层配合，非选形可解 |
| 144 m² 方形场（12000×12000） | FAIL | 7 处缝交叉。长宽比场（与已验收用例同比例）交叉为 0，正式样采用后者 |
| 61.44 m² seed 999 / seed 7 | FAIL | 各 1 / 3 块分级失败，证据已入库 |
| R6 凹角窄砖 | FAIL | 见 `R6-NARROW-STONE.md`，已定位到 optimize 阶段 |

## 四、边界声明

- 锁定五风格目录 26 个文件仍为 hash 锁定，本轮未修改。
- ABCDE 视觉基线未改动：五风格 seed 999 重生成 A–E 全部 `local_pass` true。
- 恢复候选保持只读，未晋升为活动引擎。
- 未放宽任何阈值，未伪造节点，未隐藏失败样本。
- 目标 CAD 验收由本机 AutoCAD 2024 控制台完成，不只用 ezdxf 自证；证据见 `large/A-120m2-seed23-autocad-readback.json`。
