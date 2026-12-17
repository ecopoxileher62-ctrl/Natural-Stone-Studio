# G3-31 — 第一版 Windows 实机试用包（APP-01，Issue #62）

Date: 2026-12-17
Owner: WorkBuddy / WorkBuddy Windows
Issue: #62（Windows 试用交付）、#74（G3 核心协调）
Branch: `workbuddy/g3-windows-trial-20261217`
Base: `277c3ea3849ae3a3c41e8d5790b7a6a1d35a88f7`

## 1. 交付定位

PLAN-V2.0.3 §3.1「G3 收尾/G4 开始（第一版 Windows 试用包）」：新建项目、导入实际 CAD、
选择一张已接入登记意向图、实际录入荒料及加工参数、调用真实通用生成引擎、预览、保存/重新打开项目、
输出实际 DXF。用户无需安装 Python、运行命令行、查看源码或自行排错。

**这一版是 G3 收尾的强制交付物，不替代几何 G3 技术门，也不代表 G4/G5/G6 通过。**

## 2. 交付前必须先解除的实际限制（本轮修复的四个真实缺陷）

本轮不是"再做检查程序"，而是把试用路径上**真实跑不通**的地方修掉。四个缺陷都有可复现的失败证据。

### 2.1 共享缝协调器让整场生成失败（G3-28 矩阵暴露）

冻结 G0 引擎在 120㎡ 尺度下真实运行 24 组（见 G3-28）。其中多凹角边界的凹角处产出
**3 块有效边为 3 的三角板**（roadmap 禁止形态）。冻结引擎的共享缝协调器
（PR #76 引入的 `research/g2_chatgpt/shared_seam_runtime.py`）尝试修复该缝时，
**31 个候选全部失败**：13 个未过曲率门，18 个让相邻石块失去有效性。

根因（实测，非推断）：该缝的两个相邻石块中有一个的有效边数已是 **8**，即冻结 G1 契约允许的上限。
任何能让缝不再是一条长直线段的弯曲都会把该石块推到 9 条边，触发 5–8 边硬门。
冻结引擎自身的接缝库（`field_joint.options`）同样无法修复。

**修复**：无法修复的缝保留原几何（它仍满足全部冻结 G0 硬门），并作为
**显式偏差**记录：缝索引、坐标、直线段实测长度与上限、原因。偏差写入运行清单
（`shared_seam_deviations`）、G1 结果诊断与软件界面（中文提示）。
`shared_seam_rule_satisfied=false` 与 `production_blockers` 增加
`SHARED_SEAM_RULE_DEVIATION_REPORTED`。

**没有放宽任何阈值**：已登记的规则值不变，失败照常被检测并公开。
不能被任何缝形状解释的失败仍然终止该次运行。

### 2.2 执行超时不足以完成一次真实生成

G1 请求的 `execution.deadline_seconds` 为 90 秒，冻结 G0 生成器超时同为 90 秒，
G2 工作进程适配器超时 105 秒。但已验收证据显示：独立 120㎡ 基准需要 450 秒预算，
两区域真实运行耗时 196–268 秒。**90 秒会把一次真实生成中途杀掉**，工作进程来不及输出任何
协议消息，软件表现为"生成未完成"。

**修复**：`deadline_seconds` 改为 900（契约允许 1..86400），生成器超时改为 900 秒，
工作进程超时改为由请求的 deadline 推导（deadline + 120 秒）。这是执行超时，不是几何参数，
与 G2 基准"budget 仅超时保护"的既有先例一致。

### 2.3 协议在中文 Windows 上按 GBK 解读（清洁机必现）

G1 协议是 UTF-8，但冻结工作进程用**控制台代码页**读取 stdin。中文 Windows 的代码页是 GBK，
于是工作进程读到的是乱码，直接报 `input contains non-UTF-8 codepoints` 并**没有任何输出**。
仓库开发机恰好设置了 `PYTHONUTF8=1`，把这个缺陷掩盖了；清洁机没有该变量，必然失败。

**修复**：工作进程以显式 UTF-8 字节读写 stdin/stdout，不再依赖区域设置。

### 2.4 应用向 GBK 控制台打印会终止进程

应用打印中文与单位符号（如 `m²`）。中文 Windows 的 GBK 代码页无法编码 `²`，
`print` 直接抛 `UnicodeEncodeError` 并终止进程。

**修复**：应用入口把 stdout/stderr 切换为 UTF-8（errors=replace）。

## 3. 实机功能自检（八项，全部真实执行）

`application/verify_trial_package.py` 随包发布，用**软件按钮同一条调用路径**执行，
不使用模拟数据、静态预览或历史回放。

| # | 功能 | 实测结果 |
|---|---|---|
| 1 | 新建项目 | PASS，project_id 生成 |
| 2 | 导入真实 CAD 边界 | PASS，单区域 + 内孔，源文件为真实 DXF |
| 3 | 绑定已登记意向图 | PASS，意向图条目 1 |
| 4 | 用户自行录入荒料与加工参数 | PASS，荒料规格 1（软件不预置厂家数据） |
| 5 | 调用真实生成引擎 | PASS，**97 块 / 244 缝 / 22.463 m²，引擎调用次数 1** |
| 6 | 查看实际铺装效果 | PASS，实际 CAD 折线 246 条 |
| 7 | 导出真实 DXF 图纸 | PASS，单位 mm，图层 `0A-景观主线` 2 + `OF-填充` 244 |
| 8 | 保存并重新打开项目 | PASS，重新打开后区域数 1，资产 2 |

包内**连续三次**自检均 OVERALL: PASS（清洁环境：无 PATH 上的 Python、无 PYTHONUTF8）。

## 4. 打包方式

`application/build_windows_trial.py` 可重复构建：

- 自带 Python 3.12.10 运行时（与冻结 A-1.0 锁要求的解释器版本一致）
- 自带 site-packages（numpy 2.2.6 / scipy 1.15.3 / shapely 2.1.2 / Pillow 13.0.0 /
  ezdxf 1.4.5，与冻结锁逐项一致）
- 携带应用、真实生成引擎与全部冻结数据（`architecture/G1`、`G0-LIVE-REGION`、
  `G0-FIVE-JUNCTIONS`、`G0-BOUNDARY-PROTOTYPE`、`AB-VISUAL-RESTORE`、`G0-REF-PROBE`、
  `NSS-NATURAL-SEAM-QUALITY-001`、`recovery/0.8.6`、`references/originals`、
  原始图登记册）
- **构建时用包内自己的解释器验证冻结锁**：导入冻结引擎并校验 A–E 五张登记原图，
  不通过则构建失败（`PACKAGE-VERIFICATION.json`）
- 逐文件 SHA-256 清单（`PACKAGE-MANIFEST.json`）

启动方式：双击 `启动软件.vbs`（无控制台窗口）或 `启动软件_带控制台.bat`（带日志）。

## 5. 已知限制（如实列出）

- 诊断范围：`production_released=false`；设计/加工/交付 QA 均为 NOT VERIFIED。
- 荒料与厂家参数由使用者实际输入，软件不预置、不猜填。
- 某些共享缝可能无法同时满足已登记的直线段规则（见 2.1）；软件会明确列出坐标与原因。
- **多区域 / 多外轮廓原始 CAD 尚不能生成**：冻结原生读取器只接受单一连通区域
  （`Expected one simple region with optional holes`）。多区域能力已由 G2-26、G2-27 在
  `research/g2_chatgpt/` 内实现，但尚未接入桌面应用的区域拆分路径，属 G3 后续工作。
- 施工编号、大样、工程统计、批量排样尚未包含在本版（属 G5）。

## 6. 边界

- 未改冻结 G0/G1/APP 之外的任何冻结资产；冻结锁校验通过。
- 未改 G0/G1 schema、容差政策、质量门槛或已验收布局。
- 未声称 G3 整门、G4 视觉、G5 施工、G6 发布通过。
- 技术方案、缺陷修复与内部放行由开发端自行负责；用户只做视觉与实际使用验收。
