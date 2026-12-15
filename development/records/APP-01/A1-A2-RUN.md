# APP-01 第一批（A1+A2）运行证据与状态

日期：2026-12-15（北京时间）  
执行：WorkBuddy APP-01 执行实例（WorkBuddy-APP-01-Desk）  
分支：`app/APP-01-a1-a2`，base `260e1203e338d7c08b46dbf0266ff9d30426854b`  
范围：独立应用原型 A1 + A2 + Engine Port v1.0 明确标记 Mock；不含 G2/G3 核心、不含正式产品并行源码写入。

## 实际运行命令与结果

环境：Windows 10 22H2；Python 3.13.14；PySide6-Essentials 6.12.1；ezdxf 1.4.5；rfc8785 0.1.4；Pillow 13.0.0。虚拟环境位于仓库同级 `.venv-nss-app`（D 盘），未占用 C 盘安装空间。

| 命令（仓库根目录） | 结果 |
|---|---|
| `<venv>\python.exe -m unittest discover -s tests/application -t . -v` | **PASS 14/14**，0 failure / 0 error |
| `<venv>\python.exe -m nss_app --smoke development/records/APP-01/screenshots` | **PASS**：r4、2 区域、1 张 A 原图、1 项荒料、5 张真实界面截图 |
| `<venv>\python.exe development/records/APP-01/selfcheck.py` | **PASS**：功能/性能/内存/交互四维，见 `selfcheck.json` |
| `<venv>\python.exe tools/verify_governance.py` | **PASS**：冻结原图、V2.0 总纲、入口链接、控制文件与状态一致 |
| `<venv>\python.exe -m unittest discover -s tests/governance -v` | **PASS 30/30**，0 failure / 0 error |
| `<venv>\python.exe tools/validate_g1_schemas.py` | **PASS**：请求摘要绑定、生产容差门、级配模式、拓扑/面积语义与反例全部符合冻结契约 |
| `<venv>\python.exe tools/verify_attribution.py --base origin/main` | **PASS**：1 份署名日志覆盖 39 个改动路径 |

## 功能自检（真实运行，非静态声明）

- 新建/打开/保存/另存为：使用 `.nssproj` ZIP 包；第二次保存生成 `.bak`；重开后修订号、区域、边界环、资产 SHA 全部一致。
- 原子保存与防篡改：篡改资产字节后保存被拒绝，原始 CAD 字节在导入/解析/保存/导出流程中保持不变。
- 自动保存与异常恢复：写入 `<project>.nssproj.autosave.json`，重开检测到更新恢复点并提示恢复；恢复后保留最后正式保存。
- 版本与撤销重做：命令栈正确区分 before/after 状态（本轮修复了撤销恢复错误状态的缺陷）；回退生成新修订，不删除历史。
- CAD：DXF 原生解析；`INSUNITS=0` 时拒绝猜测并要求用户选择；开环边界 FAIL 并阻断生产输入；夹具识别 2 区域、1 孔洞、1 树池障碍。
- 意向图：ABCDE 五张原图逐字节 SHA 核验通过；重复字节拒绝导入；归档不删除被项目引用的版本；每区域仅绑定一张主意向图。
- 荒料：规格 CRUD 与缺参清单（12 项必填字段）；界面无预填通用尺寸，未使用 1170×570 历史试算作为默认。
- 基础参数：接缝默认 0mm；`style_priority` 为默认级配模式，仅报告比例不强制拉比例；界面无法关闭硬几何约束。

## 四维自检（实测）

| 维度 | 结果 |
|---|---|
| 功能 | 14/14 应用测试 PASS；5 张原图哈希 PASS；三道 QA 状态均为 NOT VERIFIED（无伪造）；Engine Mock 明确标记 |
| 性能 | 窗口构造 131ms；2 区域 CAD 导入 184ms；图库+荒料设置 326ms；保存+重开 33ms；20 次导航刷新 1050ms；5 组撤销/重做 510ms（本机数据，非生产性能指标） |
| 内存/资源 | `tracemalloc` 当前 3.0MB、峰值 3.1MB（应用逻辑增量，不含 Qt/解释器静态占用）；原始资产以哈希锁定，无重复字节副本 |
| 交互流畅性 | 20 次页面切换 + 5 组撤销/重做 0 异常；无头截图证明真实控件渲染；中文界面字体已显式注册 |

## 证据文件

- 源码：`application/nss_app/**`、`application/run_app.bat`、`application/requirements.txt`
- 测试与夹具：`tests/application/**`（含 `sample_two_regions.dxf`、`open_ring.dxf`）
- 截图：`screenshots/screen_0_overview.png`、`screen_1_cad.png`、`screen_2_style.png`、`screen_3_stock.png`、`screen_4_a3_future.png`
- 运行项目包：`screenshots/smoke_project.nssproj`、`screenshots/smoke_report.json`
- 自检数据：`selfcheck.json`、`selfcheck.py`
- 认领记录：`CLAIM.md`；署名日志：`development/updates/APP-01-WorkBuddy-20261215-01.json`

## 状态分离（PASS / FAIL / NOT VERIFIED）

| 项目 | 状态 |
|---|---|
| A1 桌面壳、持久化、恢复、版本、撤销重做（原型） | PASS |
| A2 CAD 导入/边界保护/意向图库/荒料参数（DXF、原型） | PASS |
| G1 Engine Port 信封与摘要绑定、Mock 明确标记 | PASS（契约适配，非引擎运行） |
| 真实生成、风格学习、共享缝几何、三道质量门 | NOT VERIFIED（等待 Codex G2/G3） |
| 120m² 视觉、加工、施工图与 DXF 图层验收 | NOT VERIFIED |
| A3–A6 完整模块、安装包与用户使用验收 | NOT VERIFIED / 未实现 |

## 已知限制与下一批

1. DWG 需转换适配器，当前未实现；原生 CAD 参数域映射按 G1 §2.2 仍为 NOT VERIFIED。
2. 风格档案只保存精确原图身份与占位说明，不生成伪装的特征数据；真实学习由 Codex G2/G3 完成。
3. 无 Windows 安装包、无 A3–A6 功能；不得将本原型交付用户作正式使用验收。
4. 下一批：A3 生成工作区（能力协商、请求注册、进度/取消/失败/过期、Mock 非生产标记）与 A4 三道门显示/编辑骨架，保持 Engine Port v1.0 不变，等待 G2 数学模型与 Codex 接口交付后联调。
