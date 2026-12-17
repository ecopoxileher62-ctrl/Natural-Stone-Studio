# 会话交接快照 — G3 收尾 / G4 开始

执行者名字 / 开发端 / 会话ID / 时间及时区：
WorkBuddy / WorkBuddy Windows / NSS-WB-20261217-G3-WINDOWS-TRIAL / NSS-WB-20261217-G3-MULTI-REGION / NSS-WB-20261217-G4-FIVE-STYLE-120M2 / 2026-12-17 21:30 +08:00

任务Issue / PR / 分支 / base SHA：
- Issue #62（APP-01 Windows 试用包）、Issue #74（G3 核心 / G4 视觉）
- PR #78（G3-28/29/30）→ merge c2c739e；PR #79（状态收口）→ merge 277c3ea
- PR #80（G3-31 Windows 试用包）→ merge 2b93b87；PR #81（G3-32 多区域接入）→ merge 548448a
- PR #82（G4-01 五风格 120㎡）→ merge **dbe7d6737cafc4dbd19e295c4b97d39c8e5359aa**
- 分支：`workbuddy/g3-windows-trial-20261217`、`workbuddy/g3-multi-region-20261217`、`workbuddy/g4-five-style-120m2-20261217`（均已推送）
- base SHA：全部基于 `548448a42ac3da71a8b1fe52428e32c8b301dc02` 或其祖先

候选SHA：写在关联Issue/PR中，本文可指向该记录。
见 Issue #62 与 #74 的回填评论（各含 commit、Release 资产大小与 SHA-256、实测指标）。

已完成 / 未完成：

**已完成并合并到 main（当前 main = dbe7d67）**

1. **G3-28 边界类别矩阵**（PR #78）—— 120㎡ 正式样板，8 类边界 × 3 随机种子 = 24 组真实冻结 G0 执行，16 通过 / 8 未过。通过的五类（矩形/曲线/L形/U形/狭长 4:1）各 3/3，四岔 0、near 0、形态违反 0、面积误差 0、多种子稳定。三类失败为真实引擎边界，证据与失败坐标保留。

2. **G3-29 质量报告维度**（PR #78）—— 补齐 roadmap Phase 3 要求的 11 个维度。真实缺口：空洞检测全仓缺失、失败坐标在 G0→G1 转换被丢弃、只有面积级配无尺寸分布。G1 schema 未改动。

3. **G3-30 禁止形态族检测门**（PR #78）—— 九类禁止形态全部有可执行门，阈值全部溯源冻结来源（`GradingConfig`/`GradeBand`/冻结 `junctions.audit`），无一新造。在多凹角真实失败样本上与冻结引擎结论逐一对应。

4. **G3-31 第一版 Windows 实机试用包**（PR #80）—— **G3 收尾强制交付物已完成**。自包含便携包，双击 `启动软件.vbs` 即用，无需 Python/命令行/环境。八项实机自检全部真实执行通过。

5. **G3-32 多区域/多外轮廓 CAD 接入**（PR #81）—— 打通最后一个实际限制（此前能导入多区域但无法生成）。

6. **G4-01 五风格 120㎡ 正式样板**（PR #82）—— 补齐 G4 实际缺口（此前 120㎡ 只有 A 风格）。技术门 2 PASS / 3 FAIL，视觉对照材料已备。

**未完成（下一端的活）**

- **G4 用户视觉判定**：五风格形态相似度必须由用户评审，机器指标不得代替。对照材料在 `development/records/G4-WORKBUDDY/G4-01-FIVE-STYLE-120M2-20261217/visuals/`（每风格 `compare.png` + `full.png` + `detail-1..3.png`）。
- **roadmap Phase 4 的「多个不同 CAD 边界」按风格验证**：G3-28 矩阵已在 120㎡ 覆盖 8 类边界，但用的是 **A 风格密度**；五风格各自的多种边界验证尚未执行。
- **G3 整门 / G4 整门 / G5 / G6**：均仍 NOT VERIFIED。
- **待核心裁定的引擎边界（两项，勿自行改写算法）**：见下文。

修改文件、接口及数据迁移：

主要新增（均在 `research/g2_chatgpt/` 与 `application/`）：
- `boundary_class_matrix.py` + `_boundary_class_runner.py` + `test_boundary_class_matrix.py` —— 边界类别夹具与矩阵调度
- `geometry_quality_report.py` + `test_geometry_quality_report.py` —— Phase 3 质量报告与禁止形态族检测门
- `application/build_windows_trial.py` —— 可重复的 Windows 便携包构建（**构建时用包内解释器验证冻结 A-1.0 锁，不通过即构建失败**）
- `application/verify_trial_package.py` —— 随包发布的八项实机自检（走软件按钮同一条调用路径）
- `application/fixtures/single_region_with_hole.dxf`、`two_small_regions.dxf` —— 真实 CAD 夹具
- `development/records/G4-WORKBUDDY/G4-01-FIVE-STYLE-120M2-20261217/` —— 五风格驱动、视觉渲染器、两份根因诊断脚本、全部真实产物

修改（既有文件）：
- `research/g2_chatgpt/shared_seam_runtime.py` —— 无法修复的缝改为**保留原几何 + 显式记录偏差**（`shared_seam_rule_satisfied=false`、`production_blockers` 增加 `SHARED_SEAM_RULE_DEVIATION_REPORTED`），**未放宽任何阈值**；无法被任何缝形状解释的失败仍终止运行
- `research/g2_chatgpt/stone_limit_worker.py` —— 以显式预算（`EXECUTION_BUDGET_SECONDS=900`）调用**同一批冻结函数**，不改冻结文件
- `research/g2_chatgpt/native_boundary_runtime.py` —— 协议显式 UTF-8 字节读写（原按控制台代码页读 stdin，清洁机中文 Windows 必现失败且无输出）
- `research/g2_chatgpt/project_g1_request_adapter.py` / `project_region_generation.py` —— 多区域分区接入（精确选中原生实体，匹配不到仍拒绝）
- `research/g2_chatgpt/g0_generation_runtime.py`、`project_g1_request_adapter.py` —— 执行超时 90 → 900（对照已验收证据：120㎡ 基准需 450 s）
- `application/nss_app/ui/generation_page.py` —— 真实生成进度（引擎自己的 `job.progress` 百分比 + 实际用秒数）与偏差中文显示
- `application/nss_app/__init__.py` —— 入口 stdout/stderr 改 UTF-8（GBK 控制台打印 `m²` 会终止进程）

**无数据迁移，无接口破坏性变更。** G1 schema 未改动（`diagnostics.metrics` 与 `$defs.issue` 为自由对象）。

环境、依赖、安装与运行命令：

- Windows / Python 3.12.10（冻结 A-1.0 锁要求精确版本：numpy 2.2.6、scipy 1.15.3、shapely 2.1.2、Pillow 13.0.0、ezdxf 1.4.5）
- 仓库开发环境：`D:/02Working software/CHATGPT/碎拼开发工作/.venv-nss-app/Scripts/python.exe`
- 用户试用：**不需要 Python**。下载 Release 资产 → 解压 → 双击 `启动软件.vbs`

```bash
# 构建试用包
python application/build_windows_trial.py <输出目录>
# 包内八项自检（清洁环境）
<包>/runtime/Scripts/python.exe <包>/repo/application/verify_trial_package.py <输出目录> [夹具名]
# 五风格 120m²
python development/records/G4-WORKBUDDY/G4-01-FIVE-STYLE-120M2-20261217/run_five_style_120m2.py <seed> <输出目录> ABCDE 900
# 视觉对照
python development/records/G4-WORKBUDDY/G4-01-FIVE-STYLE-120M2-20261217/render_style_comparison.py <风格> <样本目录> <输出目录>
```

最后实际测试、日志、失败样本及坐标：

- `research/g2_chatgpt` 全套 **304 项 OK**（skipped=17）；`tests/application` **17 项 OK**（skipped=1）
- `tools/verify_governance.py` PASS；`tools/validate_g1_schemas.py` PASS；`tools/verify_recovery.py` PASS；governance 30/30 OK
- 署名 4 份，本轮 1 份 / 71 路径 PASS
- 冻结 G0-FIVE-JUNCTIONS、G0-LIVE-REGION、G0-BOUNDARY-PROTOTYPE、AB-VISUAL-RESTORE、`references/originals`、`architecture/G1` **零改动**
- 试用包内连续三次清洁环境（PATH 上无 Python、无 `PYTHONUTF8`）八项自检全 OVERALL PASS；包内冻结锁验证 `FROZEN_LOCK_OK`；GUI 在清洁环境真实创建并正常退出事件循环
- 五风格真实执行共 1083 s；施工 DXF 独立审计五风格全 PASS
- 失败样本（全部保留，未伪造通过）：
  - B 风格 521 块中 5 块违规（stone 41/181/187/204 有效边 9；stone 180 有效宽 112.8 mm）
  - D 风格 600 块中 2 块违规（stone 224/417 有效边 9）
  - E 风格 700 块中 3 处 near 四岔 + 16 处 `cross_or_overlap`
  - G3-28：多凹角 3 块三角板（中心 4053.7/8253.4、16193.2/8238.5 等）、树池孔洞 1 处 near 四岔、极端长宽比 `Open or intersecting stone`

已批准决策链接 / 待裁定与阻塞责任：

**已批准**：G2 技术门 PASS（PR #72，九项容差 `NSS-G2-PRECISION-APPROVED` v1.0，未放宽）；seed23 历史来源缺件停止无新线索重复搜档；厂家参数由用户实际输入，开发端不预置、不猜填。

**待裁定（属核心几何路线，下一端不要自行改写算法）**：
1. **凹角 / 孔缘的边界石块形态** —— 120㎡ 矩阵实测多凹角边界产出 3 块有效边为 3 的三角板。实测根因：缝一侧石块有效边已达冻结契约上限 8，任何使缝不再是长直线段的弯曲都会把它推到 9 条边而触发 5–8 边硬门；冻结引擎自身的接缝库同样无法修复。
2. **B/D 风格的 9 边石块在 120㎡ 尺度下无法修复**（G4-01 新增）—— 已排除预算与引擎 bug：900 s 预算重跑冻结切分实际只用 19.7 s 仍全败；遍历冻结 `_try_splits` 全部 401 个候选切点，200 个被半块不合规否决、201 个被 junction 净距否决、**0 个被接受**，即真正的几何不可行。与 G0 已有记录一致（`LARGE-SAMPLE.md` 第六节）。
3. **极大场地密度上限** —— 单区 90 m² 以上、390 块以上触发交汇门与分配预算。

下一端第一条操作 / 完成条件 / 回滚：

- **第一条操作**：读 Issue #74 的全部评论（含 2026-12-17 的 G4-01 回填），再读 `development/NEXT-ACTIONS.json` 的 `G4-01-FIVE-STYLE-120M2` 条目与 `G3-28`/`G3-29`/`G3-30`/`APP-01`/`G3-32` 条目，然后读 `development/records/G4-WORKBUDDY/G4-01-FIVE-STYLE-120M2-20261217/README.md`。
- **完成条件**：按 roadmap Phase 4 取得用户对五风格 120㎡ 样板与逐图对照的视觉结论（PASS/FAIL/NOT VERIFIED 逐风格记录）；或执行五风格各自的多种 CAD 边界验证。
- **回滚**：所有分支均可丢弃，成果已在 main 与 Release；`git checkout main && git reset --hard dbe7d6737cafc4dbd19e295c4b97d39c8e5359aa` 可回到本快照状态。

未提交或未上传材料 / 工作树状态：

- **工作树干净**，本地 main 与 origin/main 完全一致（0 ahead / 0 behind）
- 本地三个无远端的分支（`backup-before-rebase`、`integration/g0-stack`、`t2`）是历史临时分支，其**内容全部已在 main 历史中**（`git merge-base --is-ancestor` 逐提交核实），仅为旧指针，无内容缺失
- `workbuddy/g0-curve-joint-20261214` 本地比远端多 8 个提交，但这 8 个提交**全部已在 main 历史中**，且 main 上的署名日志是更新版本 —— 无需推送
- **未上传材料：无**（所有源码、测试、CAD、预览、失败样本、日志、署名均已入库；安装包以 Release 资产形式发布）

写入权：继续持有 / 明确释放 / 指定移交给谁：
**继续持有** —— 下一端可按 `development/NEXT-ACTIONS.json` 的 `inputs` 字段直接续写对应路径。既有写入分工见 `architecture/G1/G3-WORKBUDDY-HANDOFF.md`（WorkBuddy 负责测试夹具、回归执行、结构化证据、质量校验与 Windows 交付；核心几何算法路线不属 WorkBuddy 自行改写范围）。

署名JSON路径 / 输出证据路径：

- `development/updates/G3-31-WINDOWS-TRIAL-WorkBuddy-20261217-01.json`
- `development/updates/G3-32-MULTI-REGION-WorkBuddy-20261217-01.json`
- `development/updates/G4-01-FIVE-STYLE-120M2-WorkBuddy-20261217-01.json`
- `development/records/G3-WORKBUDDY/G3-28-BOUNDARY-CLASS-MATRIX-20261217/`（含 `matrix/matrix-summary.json`、24 组 `matrix/cases/`）
- `development/records/G3-WORKBUDDY/G3-29-QUALITY-REPORT-20261217/`（含 `evidence/quality-report-evidence.json`）
- `development/records/G3-WORKBUDDY/G3-31-WINDOWS-TRIAL-20261217/`
- `development/records/G4-WORKBUDDY/G4-01-FIVE-STYLE-120M2-20261217/`（含 `five-style-result.json`、`runs/`、`visuals/`）

全部成果仓库路径 / 同仓库Release附件或LFS对象 / 清单SHA256：

- Release：https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/tag/v0.1.0-trial
- 资产：`Natural-Stone-Studio-0.1.0-trial.zip`，**212 717 666 字节**，SHA-256 `a8e3b4a790e0844851a9f466b2f44f052e3c9d8cfa0cf14b086731942b8efb41`
- 包内逐文件 SHA-256：`PACKAGE-MANIFEST.json`；冻结锁验证结果：`PACKAGE-VERIFICATION.json`
- 各证据目录内 `SHA256SUMS.json`

远端获取验证方法及结果 / 仍缺少的成果（有则不能称交付完整）：

- **Release 资产已从远端重新下载并逐字节校验 SHA-256 一致**，且用下载回来的包跑通单区域与多区域两组八项实机自检
- G4-01 全部产物已核实可从 `main` 取得（README / summary / result / report / visuals / 署名 JSON）
- **仍缺少**：① G4 用户视觉结论（必须由用户作出，不可替代）；② 五风格各自的多种 CAD 边界验证；③ G3/G4/G5/G6 各门验收

聊天有效决定是否已整理入库：
是。用户 2026-12-17 的交付节点要求（不降低任何产品硬门、提前交付试用版不代表后续阶段通过）、G2 状态裁定、G3-28/29/30 与 G3-31/32、G4-01 的全部范围与技术决定，均已写入 `governance/ACCEPTANCE-LOG.md`、`CHANGELOG.md`、`TASK-BOARD.md`、`development/NEXT-ACTIONS.json` 与本快照。
