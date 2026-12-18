# UI-03 导出解锁：质量不合格只提醒，不再锁死导出

用户裁定（2026-12-18）：生成铺装不满足要求时，**导出 DXF 的按钮不得锁死**；软件只保留提醒，由用户自行决定是否导出。

## 改了什么

| 位置 | 改前 | 改后 |
|---|---|---|
| `application/nss_app/ui/workbench.py` `draw()` | `self.export.setEnabled(bool(count) and not errors)` — 有分缝偏差即锁死 | `self.export.setEnabled(bool(count))` — 有铺装即可点 |
| `application/nss_app/ui/workbench.py` `accept_layout()` | 状态栏"存在不合格分缝，已禁止导出" | "存在 N 处未解析共享缝。仍可导出 DXF，请自行确认是否采用。" |
| `application/nss_app/ui/workbench.py` `draw()` 结果栏 | "…禁止导出" | "…可导出，请自行确认" |
| `application/nss_app/ui/workbench.py` `export_file()` | 无提示，直接保存 | 有偏差时先弹确认框（默认"否"），用户点"是"才继续；失败文案由"已阻止导出"改为"导出失败：…" |
| `application/nss_app/services/planar.py` `export_plan()` | 有偏差直接 `raise ValueError("分缝仍有偏差，已拦截导出")` | 偏差与回读共享缝质量不合格降级为警告，随导出报告返回 |
| `application/nss_app/services/planar.py` | 一致性检查与质量检查混在同一处，失败即中止 | 拆出 `_audit_export()`：干净方案仍按原样严格失败；带偏差方案的一致性失败转为警告，文件照常写出并说明未通过检查 |
| `application/build_windows_trial.py` | 使用说明写"质量校验失败会阻止导出" | 改为"存在未解析共享缝时导出会先提示，由你决定是否导出" |

## 技术口径（界线）

- **仍然拦截**：区域数量不匹配、编号/几何数量不一致、外轮廓回读不一致、分缝回读不一致、重线断线未闭合、填充区域与原边界不一致、编号与实际围合不匹配、空方案。理由：这类文件是**错的**，不是不完美的。
- **只提醒**：分缝偏差（`shared_seam_unresolved`，共享缝无法在满足风格规则的前提下保持唯一缝形）、回读发现的不合格内部共享缝。理由：图纸仍可读、可核对，最终由使用者判断。
- 未放宽任何几何阈值、未改生成门、未改 `production_released=false` 状态。施工放行结论不变。

## 实际验证

1. `python -m unittest discover -s tests/application -t .` → **25 项 OK（skipped=1，真实生成实验默认关闭）**。日志见 `test-suite.log`。
2. 新增 `tests/application/test_export_unlock.py`：
   - 带 2 处偏差的真实记录版本 `development/records/UI-02/test1`（52 块）**导出成功**，返回 `deviations=2` 且 `warnings` 非空，DXF 回读单位 mm、编号数与块数一致；
   - 干净版本 `A43`（76 块）导出无警告；
   - 空方案仍被拒；
   - 破坏几何（重复分缝）仍被拒且不覆盖已有文件；
   - 离屏 UI 断言：带偏差时导出按钮 `isEnabled()` 为真，结果栏含"可导出"。
3. 实机流程 `application/verify_ui02.py` 跑真实导入 → 生成 → 保存重开 → 导出：**PASS**，窗口状态行为 `52 块 · 分缝偏差 2 · 二维试用，未作施工放行 · 首处局部坐标 (2093, 1191) mm，可导出，请自行确认`，导出 `plan.dxf` 144562 字节并回读通过。
4. 证据文件：`workspace-with-deviations.png`（带偏差时的真实界面截图）、`plan-with-deviations.dxf`（实际导出的图纸）、`test-suite.log`。

## 交付物（Release v0.2.1-trial）

| 文件 | 大小（字节） | SHA-256 |
|---|---|---|
| `Natural-Stone-Studio-0.2.1-trial.zip`（完整包，解压即用） | 212460804 | `41a4fbaa75010b66732ee0ef6d39041fdd8f8dd5ce0b2a614034d18fada6a9bf` |
| `UI03-export-unlock-patch.zip`（给已在用 0.2.0 的补丁） | 12825 | `5862519b3dde657ff1f12c28b63e38f29cad283dc357d3d23d7810a5a9fa38ee` |

获取位置：仓库 Release `v0.2.1-trial`（https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/tag/v0.2.1-trial）。关联源码 commit `f63273b`，分支 `workbuddy/fix-export-unlock-20261218`，PR #92，Issue #91。

补丁包内容为 `repo/application/nss_app/ui/workbench.py` 与 `repo/application/nss_app/services/planar.py`（均已含 #88 导入修复）加一份中文说明；解压到「启动软件.vbs」所在文件夹并覆盖同名文件即可。

## 真实 0.2.0 官方包上的改前 / 改后对照

见 `package-verification.log`：官方 v0.2.0-trial 下载包（SHA-256 与仓库登记值一致）原样解压后按钮 disabled、提示「禁止导出」、导出服务抛「分缝仍有偏差，已拦截导出」；覆盖补丁后同一台机器同一份数据，按钮 enabled、提示「可导出，请自行确认」、导出成功（52 块 / 118 缝 / 2 处偏差写入警告），DXF 回读单位 mm、编号数一致。界面截图为 `patched-0.2.0-workspace.png`。

## 边界

- 只改二维试用版（UI-02 单窗口工作台）的导出行为，不涉及加工编号层、大样、统计等 G5 能力。
- 导出的仍是"二维设计试用"文件，编号层与围合回读通过不等于施工放行。
- 视觉相似度与施工功能验收仍由用户另行判定，本项不冒充通过。
