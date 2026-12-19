2026-12-19 Codex 按用户要求停止写入并交接 WorkBuddy。G5 暂停，优先荒料极限尺度、大小比例、B 生成和接缝控制。未发布新版。详见 [WorkBuddy 接手提示词](development/records/G4-CODEX/STYLE-B-1219/WORKBUDDY.md) 和 PR #100。

2026-12-19 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · G4 五风格比例与方向修复 · #95、#74、PR #100。分支 codex/g4-style-1219，基线 WorkBuddy 0bd914b，试用源码 d1695c5，已发布 [v0.3.1-trial](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/tag/v0.3.1-trial)。[实测与失败记录](development/records/G4-CODEX/STYLE-1219/README.md) · [原图和工作台对照](development/records/G4-CODEX/STYLE-1219/COMPARE.md)。五风格各自完成 120㎡ 与南京第 9 区生成和 DXF 回读。面积分布更接近 G0，仍有分缝偏差，10 秒、视觉及施工未放行。技术自复核，未合入主干，原 #96 与 WorkBuddy 分支未改。Codex 完成本轮后停止源码写入，下一端核对 #95 和 PR #100 最新提交后登记单写，先检查 final/B 下 layout.json 中 112 处偏差的直段长度与两侧有效边。

## 2026-12-19 · #95 用户实机反馈：五风格雷同、大小均匀 —— 尺寸分布被迭代排序丢掉

WorkBuddy / WorkBuddy Desktop Windows / NSS-WB-20261219-G4-SIZE-DISTRIBUTION，分支 work/perf01-g3，基线 2657175。用户在试用包 `v0.3.0-trial` 上实测：**「5种风格生成的铺装还是雷同，没有g0视觉验收后的效果呢，且大小很均匀，没有意向图的大小分布比例」**。**这条反馈是对的**，本轮把根因量到了。

**复现**：同一张图、同一种子、同一密度，只换风格 —— 五风格的石块面积离散 CV 是 0.127 / 0.131 / 0.285 / 0.269 / 0.353，而剖面要求的是 0.571 / 0.738 / 0.445 / 0.425 / 0.572，G0 已验收样板是 0.423 / 0.543 / 0.308 / 0.336 / 0.392。**五个风格的石块大小区间几乎重合**，这就是「雷同」和「大小很均匀」。

**根因（量出来的，不是猜的）**：G4-02 蜂窝感修复引入的「拓扑缺陷优先排序」。容量求解本身是好的（迭代 1 就把面积误差从 12.69 打到 0.19、面积 CV 从 0.105 拉到 0.458 ≈ 目标 0.437），但排序把「缺陷数」放在「面积误差」前面：收敛后的布局带 1 个拓扑缺陷，初始的均匀布局 0 个 → **整次求解被判为不如初始布局而丢掉**，石块全部一样大。与种子有关（999 保留、43 丢失），所以当时没被看见。逐区扫描：南京 25 区、应用默认种子 44，**4 个区**（2/3/5/25）丢掉分布。

**修法**：尺寸是第一判据，拓扑缺陷是同一判据下的次序 —— 在达到目标面积的候选里选缺陷最少的；一个都没达到时保留面积误差最小的。冻结 G0 自己的容量求解本来就没有这个缺陷排序。

**修复后**：五风格在同一区同一种子上 CV 变成 0.370 / 0.458 / 0.293 / 0.269 / 0.353，**风格之间分得开**（B 的石块系统性偏小、C 最均匀），全部 `local_pass=true`、0 违例。120 m² 正式基准的面积离散 CV 从 0.359 抬到 **0.375**（验收标准 0.391、G0 五风格均值 0.400）。

**如实记录的代价**：120 m² 基准的未解析共享缝由 15 升到 **25**（大小相邻的两块之间缝更长更直，更容易触发登记规则；偏差是警告级不是硬门）；部分区域需要更多种子尝试，生成变慢。

**未做**：风格剖面的**接缝方向分位（direction_quantiles）**还没进节点优化 —— 冻结 G0 的 `adjust` 步骤按它调整缝方向分布，那正是「折叠感」的来源，也是与已验收样板剩下的主要差距；参考 G0 的**再居中循环**也还没移植（25 区里仍有 2 个区只部分收敛）。冻结文件未改、阈值未改、生成门未改、`production_released` 仍为 false。证据 `development/records/G4-WORKBUDDY/G4-04-SIZE-DISTRIBUTION-20261219`。

## 2026-12-19 · #95 Windows 试用包 v0.3.0-trial 已发布（G6 技术侧）

WorkBuddy / WorkBuddy Desktop Windows / NSS-WB-20261219-G3-PARTITION，分支 work/perf01-g3，基线 59a28c2。**Release `v0.3.0-trial` 已发布**：`Natural-Stone-Studio-0.3.0-trial.zip`（212525954 字节，SHA-256 6f9b0f05895a2ab495290afe123815cd622c237f78cad36e9402138e707854f0），**已从远端重新下载并逐字节核对一致**；标签 `v0.3.0-trial` 指向承载本次改动的提交 59a28c26。

**发布前修掉一个既有缺陷**：应用的项目文件比 G2 托管资产桥接的必需字段集多一个 `workspace` 字段（UI-02 批次 733cdd7 引入），导致**应用侧真实生成路径一直在拒绝自己的项目包** —— 包内自测第 5 步报 `PROJECT_FIELD_SET_INVALID`。按项目包契约「未知可选元数据要保留、只有未知的必需字段才挡开」处理：必需字段集仍严格，`workspace` 作为已知可选字段被接受并保留（它不带引擎输入，引擎绑的是区域/意向图/荒料记录）。

**包内自带解释器实机自测八步全过**：新建项目 → 导入真实 CAD 边界 → 绑定已登记意向图 → 手工录入荒料与加工参数 → 调用真实生成引擎（97 面 / 244 缝 / 22.463 m² / 引擎调用 1 次）→ 查看实际铺装（246 折线）→ 导出真实 DXF 并重开（单位 4、图层 0A×2 与 OF×244、252624 字节）→ 保存并重新打开项目（1 区 / 2 资产）。构建时包自己对着冻结 A-1.0 锁校验：7554 文件 / 561237277 字节。证据 `development/records/G3-WORKBUDDY/NANJING-PARTITION-RECOVERY-20261219/trial-package-self-test.json`。

**试用包不是施工放行**：`production_released` 仍为 false，视觉验收仍待用户判定，荒料套裁与 XLSX/PDF 未做。

## 2026-12-19 · #95 南京失败区根因（分区自交）与种子恢复 · G5 编号大样与统计

WorkBuddy / WorkBuddy Desktop Windows / NSS-WB-20261219-G3-PARTITION，分支 work/perf01-g3，基线 2b69721。**南京原图 25 区由 17 通过 → 24 通过**（`application/verify_field.py` 真实实跑，A43/1800×1200/密拼）。分区自交的 6 个区（8/11/12/13/15/24）与 6 区全部转为通过；只剩 14 区，其原图左侧有一段平均宽约 80 mm 的尖刺楔形，盖住它的石块有效宽恒在 80 mm（低于 200 mm 下限），合并到三方后长宽比 6.39 仍超 2.6 —— 是原图轮廓性质，需设计侧改边界或核心裁定。

**根因**：上一步留下的 8 个失败区里有 6 个是同一类 —— **分区节点图非平面**（两条内部缝互相穿过 → 拥有它们的那块石没有闭合面 → `Open or intersecting stone`）。新增 `research/g2_chatgpt/partition_probe.py` 在分缝之后、交点优化之前截停，用**直线节点图交叉**判定，25 s/种子。交点优化的两个杠杆都够不着：可滑动接点的判据与冻结 `plan_slides` 逐条一致，而**每个区至少有一对交叉缝的四个端点全是内部节点**；变体库穷举 12 对 × 25 组合，**干净组合 0/25**。

**修法**：(1) 新增 `research/g2_chatgpt/partition_guard.py` —— 先用冻结变体库尝试重选修复（要求交叉消失、不产生新交叉、涉及石材全部过整门），仍不可修且无可滑动接点时判「分区坏了」并**快速失败**（约 13 s），不再烧 900 s 预算；桌面路径与应用真实生成路径都生效。(2) **种子恢复**（冻结 G0 自带机制，非新发明）：请求种子不过硬门时依次试 `seed, seed±1, seed±2`，每次都是同一引擎、同一区域、同一阈值，记录 `requested_seed`/`effective_seed`/`seed_attempts`。**首次即通过的区域输出逐字节不变**：1 区 `layout.json` SHA-256 与 `field-handoff.json` 登记值相同。6 区原「9 边石块 + 长宽比 2.801」是**种子相关**的，换分区即消失。

**G1 契约本来就有恢复字段**（`seed_execution`：requested/effective/attempts，尝试 ≥ 2 时 schema 强制 `recovery_policy_id`），所以应用真实生成路径（A3）也拿到恢复：`managed_g0_generation_runtime` 的绑定检查改读结果里的请求/生效种子，策略 id `g2-managed-seed-recovery-v1`。

**G5**：A5 两页从占位页变成真实页面 —— 「07 编号与大样」与「08 统计与导出」。数据源是引擎真实结果：轮廓环由缝引用重建，**重建面积与引擎存档逐块零差**；「相同轮廓 + 加工签名」合并规则（轮廓规范化后取摘要，签名含荒料/厚度/锯缝/留边）；施工图 DXF 用 0A/OF/0F 契约图层，编号、大样、统计三件互相一致。

测试 `tests/application` 43 项 OK（skipped=1）；新增 `test_partition_guard` 8 项 PASS；引擎侧测试全 PASS；`verify_governance.py` PASS。证据 `development/records/G3-WORKBUDDY/NANJING-PARTITION-RECOVERY-20261219` 与 `development/records/G5-WORKBUDDY/G5-01-NUMBERING-DETAIL-STATISTICS-20261219`。**未改冻结文件、未改任何几何阈值、未改生成门、未改 `production_released=false`，施工放行结论不变。**

## PERF-01 · 深度优化与曲线导出

2026-12-18 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · #95 Draft PR #96 chatgpt/perf01-baseline-instrumentation。用户指定交接 WorkBuddy。Codex 停止开发并释放专项源码写入权，WorkBuddy 为下一位唯一写入人，待登记。基线 cff789a，未发布检查点。先读 development/records/PERF-01/WORKBUDDY.md 和 field-handoff.json，先复现南京 4、6 区，再按 G3、G4、G5、G6 顺序推进。 证据 development/records/PERF-01。已交接，未作施工放行。

## PERF-01 · 深度优化与曲线导出

2026-12-18 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · #95 Draft PR #96 chatgpt/perf01-baseline-instrumentation。源码 51e794f 已通过 CI 50242443085。Release v0.2.4-perf01-51e794f，远端 SHA-256 已核对。120㎡ 三次中位 32.77 秒，独立包 32.86 秒，未达 10 秒。已验证 WorkBuddy 曲线导出及真实样板，凸度和孔洞仍有围合警告。下一步先读 DEEP.md，分析 52128 次候选评分的几何计算与传输。 证据 development/records/PERF-01。Codex 保留本专项写入权，未作施工放行。

## PERF-01 · 深度优化与曲线导出

2026-12-18 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · #95 Draft PR #96 chatgpt/perf01-baseline-instrumentation。基线 d1afff3，已包含 WorkBuddy 0.2.2 #98。复用候选测量、并行原缝及石材检查、按双方依赖调度。A43 120㎡ deep3 首测 32.67 秒，输出与原版字节相同。下一步复测并验证新包弧线、凸度和孔洞导出。 证据 development/records/PERF-01。Codex 保留本专项写入权，未作施工放行。

## PERF-01 · Windows 实测与试用包

Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · 2026-12-18 · #95 Draft PR #96 chatgpt/perf01-baseline-instrumentation，源码 878d351，Release v0.2.3-perf01-878d351。120㎡ A43 原版 685.71 秒，三次中位 64.74 秒，发布包 67.69 秒，输出逐块相同，7 处原有偏差。10 秒和施工放行未通过。测试、失败与下载清单见 development/records/PERF-01/WINDOWS.md。首轮 CI 因测试进程复用失败，已隔离。下一步先核对 #96 最新检查，再分析分缝评分与共享缝协调。Codex 保留专项写入权，未并入 main。

## PERF-01 · #95 PR #96

2026-12-18 Codex Desktop Windows · Codex 01a28436-2ed9-7bc3-9884-557d52154e99 · #95 PR #96 chatgpt/perf01-baseline-instrumentation 基于 1744c17 + main 258da1a。恢复冻结文件，保留完整移动与质量检查，接入空间索引、分缝并行、可取消进度。120㎡ A43 首轮 68.51s，第二轮首测 59.76s，7 处偏差，原版仍在运行，尚未放行。证据 development/records/PERF-01。Codex 持有本专项写入权，下一步比较 base 和 r1 至 r3。

## 2026-12-18 · #97 曲线边界导出（UI-04）· 第二批：发布与合并

WorkBuddy / WorkBuddy Desktop Windows / aac542ab-cc37-4213-a54c-37893209dd12，分支 workbuddy/fix-curved-export-20261218-release，基线 73fd272。**PR #98 已合并到 main（merge commit 73fd272），governance 检查通过。** Release `v0.2.2-trial` 已发布：完整包 `Natural-Stone-Studio-0.2.2-trial.zip`（212462475 字节，SHA-256 efcf0e30f0c713d0d33de6ece5ef4c34db8608780155b6111b874c86d11dd03b）与补丁 `UI04-curved-export-patch.zip`（14432 字节，SHA-256 e5bf57ba4cad62cdc050d21f7956f032ec05a9f7d87d4d96caaa3cd12386a8e6），两件均已从远端重新下载并核对哈希一致；标签已指向合并提交。**下一步：用户实机重试该图纸的导出**；丁字接点提醒来自冻结引擎缝网拓扑，只如实报告未改引擎。

## 2026-12-18 · #97 曲线边界导出（UI-04）

WorkBuddy / WorkBuddy Desktop Windows / aac542ab-cc37-4213-a54c-37893209dd12，分支 workbuddy/fix-curved-export-20261218，基线 11a25ab。用户实机反馈：v0.2.1 上导出报「当前编号导出支持闭合直边轻量多段线。曲线和其他实体仅供预览。」，带圆弧/凸度/圆/样条的图纸完全导不出。**导出改用引擎同一套区域模型**：边界取自生成时实际使用的那批源实体并原样输出（圆弧仍是圆弧、凸度仍是凸度、圆仍是圆），审计改用引擎的精细边界路径；直边图纸保持原来的严格口径，曲线带来的面积差与丁字接点未闭合间隙作为提醒写入导出报告、不阻断导出，结构性错误仍然拒绝导出。三个登记曲线样例用真实引擎生成后导出全部成功（arc 38 块零提醒 / bulge 39 块 / hole 39 块），0.2.2 正式包内用包自带解释器复测同样通过。测试 `tests/application` 30 项 OK（skipped=1）。Release `v0.2.2-trial`：完整包 212462475 字节（SHA-256 efcf0e30…d03b）、补丁 14432 字节（SHA-256 e5bf57ba…8e6）。证据 development/records/UI-04-curved-export。下一步：用户实机重试该图纸的导出；施工放行与加工编号/大样/统计仍属 G5，未触及。

## 2026-12-18 · #91 导出解锁（UI-03）· 第三批：已合并与交付状态

WorkBuddy / WorkBuddy Desktop Windows / aac542ab-cc37-4213-a54c-37893209dd12，分支 workbuddy/fix-export-unlock-20261218-followup，基线 481b259。**PR #92 已合并到 main（merge commit 481b259），governance 检查通过。** Release `v0.2.1-trial` 的标签已从修复前的 914ec7b 改指到 481b259，按标签下载的源码与发布的安装包是同一份代码。交付物：完整包 `Natural-Stone-Studio-0.2.1-trial.zip`（212460804 字节，SHA-256 41a4fbaa…a9bf）与补丁 `UI03-export-unlock-patch.zip`（12825 字节，SHA-256 5862519b…38ee），两件均已远端下载核对一致。**下一步：用户实机试用该导出行为**；导出解锁只解决"能不能导出"，不解决施工放行，加工编号/大样/统计仍属 G5。

## 2026-12-18 · #91 导出解锁（UI-03）· 第二批：发布与证据

WorkBuddy / WorkBuddy Desktop Windows / aac542ab-cc37-4213-a54c-37893209dd12，分支 workbuddy/fix-export-unlock-20261218，基线 f63273b。Release `v0.2.1-trial` 已发布：完整包 `Natural-Stone-Studio-0.2.1-trial.zip`（212460804 字节，SHA-256 41a4fbaa75010b66732ee0ef6d39041fdd8f8dd5ce0b2a614034d18fada6a9bf）与给现有 0.2.0 的补丁 `UI03-export-unlock-patch.zip`（12825 字节，SHA-256 5862519b3dde657ff1f12c28b63e38f29cad283dc357d3d23d7810a5a9fa38ee），两件均已从远端重新下载并核对哈希一致。真实 0.2.0 官方包改前/改后对照见 development/records/UI-03-export-unlock/package-verification.log：改前按钮锁死并抛「分缝仍有偏差，已拦截导出」，覆盖补丁后按钮可用、导出成功并写出 2 处偏差警告。PR #92 待合并，源码 commit f63273b。

## 2026-12-18 · #91 导出解锁（UI-03）

WorkBuddy / WorkBuddy Desktop Windows / aac542ab-cc37-4213-a54c-37893209dd12，分支 workbuddy/fix-export-unlock-20261218，基线 914ec7b。生成铺装存在分缝偏差（未解析共享缝）时，导出 DXF 按钮不再锁死：取消 `setEnabled(..., not errors)` 的硬锁，导出服务不再以「分缝仍有偏差」直接抛错，改为质量提醒 + 导出前确认框，由用户自行决定；结构性错误（区域数量、编号/几何数量、回读不一致、重线断线未闭合、填充区域不一致、编号与围合不匹配、空方案）仍然拒绝导出。未放宽任何几何阈值，未改生成门，施工放行结论不变。测试 `tests/application` 25 项 OK（skipped=1）；带 2 处偏差的真实记录版本实机导入→生成→重开→导出 PASS，证据见 development/records/UI-03-export-unlock。试用包与补丁见 Releases v0.2.1-trial。下一步：用户实机试用该导出行为；视觉与施工功能验收仍按原门进行。

## 2026-12-18 · #88 闭合 CAD 导入

Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99，分支 codex/dxf-import-01a28436，基线 b6080ee。0.2.0 导入补丁和实测见 development/records/UI-02-import88。毫米经确认，两图识别 1/25 区域，保存重开通过。未验证大场生成和带弧编号导出。应用路径推送后释放。下一步执行 python -m unittest tests.application.test_import88，再验证带弧生成。#87 为独立历史交接草稿。

# Changelog

## 2026-12-17 — G4-01 ABCDE 五风格 120㎡ 正式样板与等比例视觉对照（Issue #74）
- 补齐 G4 的实际缺口：核对发现 **120㎡ 正式样板此前只有 A 风格**（G2 basemark），B/C/D/E 只有 G0 的 6㎡ 小样（26/43/30/35 块），五风格在正式尺度的表现从未执行过。roadmap Phase 4 要求「五种风格分别在 120 m² 正式样板…验证；输出全图和局部细节」并「逐风格记录 PASS/FAIL/NOT VERIFIED」。
- 复用**与 A 风格 basemark 同一台冻结五风格引擎** `large_sample.generate`，场地与块数按冻结已验收用例 `five.CASES` 的密度推导，五风格直接可比。每风格**一次 generate 调用**，无 seed scan、无重试、无参数扫描、无阈值改动。A 风格未重跑（已合格的 basemark 登记为 A 条目，重跑已合格样板属 roadmap 禁止的重复）。
- 结果（技术门 **2 PASS / 3 FAIL**）：A PASS（761 块，登记）、C PASS（860 块，310 s，零违反）、B FAIL（521 块，197 s，4 块 9 边 + 1 块有效宽 112.8 mm）、D FAIL（600 块，187 s，2 块 9 边）、E FAIL（700 块，199 s，3 处 near 四岔 + 16 处 cross/overlap）。五风格施工 DXF 独立审计全部 PASS。**视觉相似度未判定** —— roadmap 明写由用户视觉评审确认，机器指标不能冒充人眼相似度。
- B/D 的 9 边石块已定位到根因：**不是预算耗尽**（以 900 s 预算重跑冻结切分实际只用 19.7 s，4 块仍全败），而是真正的几何不可行 —— 遍历冻结 `_try_splits` 的全部 401 个候选切点，200 个被半块不合规否决、201 个被 junction 净距否决、0 个被接受。这与 G0 已记录的 120㎡ 9 边砖结论一致（`LARGE-SAMPLE.md` 第六节），属分区与拓扑层的核心几何限制，本项不改写算法，保留最小反例与失败坐标交核心裁定。
- 新增 `render_style_comparison.py`：从**真实生成的 `geometry.json`** 重建每块石头轮廓，输出全图、三处真实局部细节、以及登记原图与软件真实输出的**等比例**对照（比例基准为该风格已验收用例，即原图的物理范围；原图只缩放，不裁切、不重绘、不补画）。
- 实现中修正过一次真实错误：首版对照把两侧各自缩放到同高，造成「软件输出石块更小更密」的**尺度错觉**；逐块核对后确认块尺寸本身一致，改为同一 mm/像素后对照才成立。
- 冻结资产零改动；失败风格保留全部证据与坐标，未伪造通过。

## 2026-12-17 — G3-32 多区域 / 多外轮廓 CAD 接入桌面应用（Issue #62）
- 打通 G3-28 交付说明里列出的最后一个实际限制：此前桌面应用能导入多区域 CAD，但**无法生成**（冻结原生读取器只接受单一连通区域，报 `SOURCE_TOPOLOGY_INVALID`）。现接入 G2-27 已合并的冻结多外轮廓分区能力，多区域 CAD 可在软件内真实生成。
- 导入侧：多外轮廓图纸的预览环改由冻结 `multi_outer_source.build_multi_outer_boundaries` 产生（每个外环区域用其**自己的**原生实体），不再使用应用自有解析器的近似环，因此项目区域与原始 CAD 逐环吻合。
- 请求侧：`project_g1_request_adapter` 在单一区域原生读取器拒绝多外轮廓时，改用冻结分区器确定该区域**确切的**原生实体集合（`entity_handles`），并逐个候选区域用既有的预览一致性检查筛选，**只有一个区域吻合才接受**；G1 边界仍绑定原始源摘要。
- 执行侧：为每个区域写出**精确选中原生实体**的 native view，工作进程只重新打开本区域的实体，与 G2-27 的设计一致。
- 共享缝偏差匹配修正：工作进程在**局部坐标**（已减去图纸原点）报告无法修复的缝，而写出的 DXF 是**世界坐标**；匹配前按同一原点换算，否则已报告的偏差会被误判为"未知缺陷"而终止运行。
- 冻结引擎执行预算：`curve_trial` 写死的 38s/80s 分配与选缝超时对数百块的大场地不够（107 m² 区域需 465 块 → `Shape allocation timeout`）。与 G3-28 同样的做法：在 worker 内以显式预算调用**同一批冻结函数**，不改冻结文件（`EXECUTION_BUDGET_SECONDS = 900`）。
- 实测：小型双区域图（2 × 3000×2000 mm）在**清洁环境**的包内八项自检全部通过（**52 块 / 118 缝 / 12.000 m² / 引擎调用 2 次**，导出真实 DXF mm）；单区域路径不受影响（97 块 / 244 缝 / 22.463 m²）。
- 测试更新：`test_multiple_outer_regions_rejected_without_selection_guess` 改为断言**新的更强契约**——多外轮廓被精确选中且只携带该区域实体，且匹配不到任何区域时仍被拒绝（不猜、不静默替换）。
- 自检：`research/g2_chatgpt` **304 项 OK**（skipped=17）；`tests/application` 17 项 OK（skipped=1）。
- 边界：多区域**极大**场地（单区 90–107 m²、390–465 块）仍会触发冻结引擎在���密度下的交汇门与分配预算，属冻结引擎密度上限，需核心负责人裁定；本项不声称该规模通过。

## 2026-12-17 — 第一版 Windows 实机试用包（APP-01 / PLAN-V2.0.3 §3.1，Issue #62）
- 交付**自包含 Windows 便携包**：自带 Python 3.12.10 运行时与 site-packages（numpy 2.2.6 / scipy 1.15.3 / shapely 2.1.2 / Pillow 13.0.0 / ezdxf 1.4.5，与冻结 A-1.0 锁逐项一致）、应用、真实生成引擎与全部冻结数据。**用户双击 `启动软件.vbs` 即可，无需安装 Python、命令行或配置环境。**
- 新增 `application/build_windows_trial.py`：可重复构建，**构建时用包内自己的解释器验证冻结锁**（导入冻结引擎并校验 A–E 五张登记原图），不通过即构建失败；输出逐文件 SHA-256 清单 `PACKAGE-MANIFEST.json` 与 `PACKAGE-VERIFICATION.json`。
- 新增 `application/verify_trial_package.py`：随包发布的实机自检，走**软件按钮同一条调用路径**，八项全部真实执行：新建项目 / 导入真实 CAD / 绑定登记意向图 / 用户自录荒料与加工参数 / 真实生成（**97 块、244 缝、22.463 m²、引擎调用 1 次**）/ 查看实际铺装 / 导出真实 DXF（mm，图层 `0A-景观主线`+`OF-填充`）/ 保存并重开项目。**包内连续三次清洁环境（无 PATH 上的 Python、无 PYTHONUTF8）均 OVERALL: PASS。**
- 界面新增**真实生成进度**：显示引擎自己的 `job.progress` 百分比与实际用秒数，不编造进度；未满足已登记直线段规则的共享缝在界面上以中文列出坐标、直线段实测长度/上限与原因。

修复四个**真实跑不通**的缺陷（均有可复现证据，非新增检查程序）：
1. **共享缝协调器让整场生成失败**：G3-28 矩阵实测多凹角边界产出 3 块有效边为 3 的三角板；协调器 31 个候选全败（13 曲率门、18 相邻石块失效）。根因实测：该缝一侧石块有效边已是 8（冻结契约上限），任何让缝不再是一条长直线段的弯曲都会把它推到 9 条边而触发 5–8 边硬门。修复：无法修复的缝保留原几何（仍满足全部冻结 G0 硬门）并作为**显式偏差**记录（缝索引、坐标、直线段实测长度与上限、原因），写入运行清单、G1 诊断与软件界面；`shared_seam_rule_satisfied=false` 且 `production_blockers` 增加 `SHARED_SEAM_RULE_DEVIATION_REPORTED`。**未放宽任何阈值**，无法被任何缝形状解释的失败仍终止该次运行。
2. **执行超时不足以完成一次真实生成**：`deadline_seconds` 90 秒、生成器超时 90 秒、工作进程超时 105 秒，而已验收证据显示 120㎡ 基准需 450 秒、两区域真实运行 196–268 秒。改为 900 / 900 / 由请求 deadline 推导（+120）。属执行超时，非几何参数。
3. **协议在中文 Windows 上按 GBK 解读**：冻结工作进程用控制台代码页读 stdin，清洁机必然报 `input contains non-UTF-8 codepoints` 且无任何输出（仓库开发机的 `PYTHONUTF8=1` 掩盖了它）。改为显式 UTF-8 字节读写。
4. **应用向 GBK 控制台打印会终止进程**（`m²` 无法编码）：应用入口把 stdout/stderr 切换为 UTF-8（errors=replace）。

- 边界：本版属 G3 收尾交付物，**不替代几何 G3 技术门**；`production_released=false`，设计/加工/交付 QA 均 NOT VERIFIED。**多区域/多外轮廓原始 CAD 尚不能生成**（冻结原生读取器只接受单一连通区域），该能力已由 G2-26/G2-27 在 `research/g2_chatgpt/` 实现但尚未接入桌面应用的区域拆分路径，属 G3 后续工作。施工编号/大样/统计/批量排样属 G5。

## 2026-12-17 — G3 Phase 3 质量报告维度补齐与禁止形态族检测门（G3-29 / G3-30）
- 核对 roadmap Phase 3「质量报告包括覆盖、重叠、空洞、面积守恒、边数、节点、共享边、边界、级配、尺寸和失败坐标」后确认三项真实缺口并补齐：
  - **空洞（void）检测全仓缺失** → 新增基于 `domain.difference(merged)` 的空洞检测，输出空洞面积与中心坐标；
  - **失败坐标在 G0→G1 转换时被丢弃**（`g0_bridge.py` 的 `diagnostics.failures` 硬编码 `[]`）→ 改为写入冻结引擎 violations 的 `center` 与 `entity_ids`；
  - **只有面积级配、无尺寸分布** → 新增 P/M/S 尺寸带直方图与 V2.0 参考区间。
- 核对 roadmap Phase 3 九类禁止形态后确认：仅四岔/十字缝有显式门（冻结 `junctions.audit`），其余七类无检测门。新增检测门覆盖三角板、规则四边板、尖楔、狭长碎片、哑铃形、严重凹陷/窄颈、长贯通缝、机械网格。
- 全部阈值溯源到既有冻结来源，**无一新造**：有效边 5..8 来自批准语义边政策与冻结 G1 契约；P/M/S 尺寸带 S 200..500 / M 500..1200 / P 1200..1800 mm、最小有效宽 200 mm、最大长宽比 2.6 来自冻结 `natural_stone_studio.core.grading` 的 `GradingConfig`/`GradeBand`；四岔与 near-four-way 来自冻结 `junctions.audit`；面积守恒容差来自已批准的 `area_conservation_tolerance_mm2`。
- 两个关键实现决定：① 不在报告层重跑冻结 `ring_edges` 计数器——其导入会触发 `field_locked.bootstrap()` 一次性引导并破坏冻结 G0 回归，改为读取冻结引擎自报的 `circular_edges`；② 优先使用引擎自报的 `effective_width_mm` / `aspect_ratio`（初版本地重算长宽比得 86.9 这类不可能值，真实石块为 1.19–2.42）。
- 新增 `research/g2_chatgpt/geometry_quality_report.py` 与 21 项单元测试；`g0_bridge.build_g1_result` 接入质量报告与失败坐标。**G1 schema 未改动**（`diagnostics.metrics` 与 `issue` 为自由对象）。
- 真实输出验证：归档真实 120m² A 风格 G0 输出经真实 G0→G1 转换 → 761 面、覆盖差 0、重叠 0、空洞 0、失败 0、边数分布 5:64/6:162/7:207/8:328（与 G2 独立基准逐项一致）、无机械网格、无长贯通缝。
- 自检：`research/g2_chatgpt` 全套 283 项 OK（skipped=17）；质量报告专项 21/21 OK；冻结 `field_locked.bootstrap` 契约未被破坏。
- 边界：只做测量与检测，不改几何、不改算法路线、不放宽阈值；未改冻结 G0/G1/APP、ABCDE、G1 schema、容差政策、质量门槛。禁止形态族的视觉判定属 G4 用户验收。G3 整门仍 NOT VERIFIED。

## 2026-12-17 — G2 技术门状态同步 + G3 边界类别矩阵回归立项（G3-28，Issue #74）
- 任务清单同步到 GitHub 实际事实：`development/NEXT-ACTIONS.json` 的 `G2-CODEX-MODEL` 由 `BLOCKED` 改 `DONE`（G2 技术门 2026-12-17 正式 PASS，PR #72；九项容差批准 v1.0、独立 120m² 基准真实运行、用户声明生产参数解耦，decision=PASS、blockers=[]）、`APP-01-WORKBUDDY` 由 `OPEN` 改 `DONE`（A1+A2 已由统一候选 PR #71 合并，实际应用 17/17 PASS）；新增 G3 任务 `G3-28-BOUNDARY-CLASS-MATRIX`（roadmap Phase 3 边界类别矩阵，Issue #74）。
- `TASK-BOARD.md` 的 G2 行由 `BLOCKED` 改 `PASS（技术门）`、G3 行由 `BLOCKED` 改 `IN PROGRESS`；`HANDOFF.md` 与 `CURRENT-VERSION.json` 的当前门表述同步为 G2 PASS / active_gate=G3。
- 新增 `research/g2_chatgpt/boundary_class_matrix.py`：roadmap Phase 3 点名的 8 类边界（矩形/曲线/L/U/狭长/多凹角/树池孔洞/多区域）确定性 DXF 构造、每类净铺装面积统一归一到 120㎡、冻结引擎调度与结构化矩阵摘要（JSON+CSV）。
- 新增 `research/g2_chatgpt/_boundary_class_runner.py`：每类每种子独立新解释器调用冻结 G0 原生曲线路径（`curve_trial` 链），把小样写死的执行超时替换为显式预算，**未编辑任何冻结文件**；风格档、几何路径、容差政策与硬门均未改。
- 新增 `research/g2_chatgpt/test_boundary_class_matrix.py`：14 项单元测试（夹具可重复、8 类字节互异、几何简单无重复顶点、各类净面积 120㎡、失败证据不被隐藏、摘要与 CSV 统计一致）。
- 先行实测：矩形类 120㎡ 800 块 `local_pass=true`、800 面、面积误差 0、重叠 0、四岔 0、violations 0（229s）；曲线类同参数 `local_pass=true`、800 面、四岔 0、violations 0（240s）。
- 开发过程中定位并修复 4 个真实缺陷：狭长类夹具与矩形类字节相同、曲线环重复顶点、multi_concave 环自交、各类别面积未归一（54–120㎡ 不等）；另定位冻结引擎 `regions` 路径的适用边界——其 `closed_walls` 要求边界环每个顶点都是墙体接点，故密集/曲线边界必须走原生 `curve_trial` 路径。
- PR #63/#65/#66 按 GitHub 记录裁定保留（只读历史研究证据 / 原作者分支归属），已在各 PR 补状态注释说明取代关系与当前门状态，正文中的「G2 仍 NOT VERIFIED / G3 BLOCKED」为当时快照。
- 边界：仅 G3-28 一个有界任务与状态同步；G3 整门、G4 视觉、G5 施工/加工、G6 发布仍未验收。冻结 G0/G1/APP、ABCDE 原图、容差政策、质量门槛与已验收布局零改动。

## 2026-12-15 — G1 技术架构收口与 APP-01 交接
- PR #60：CAD 来源映射、RFC 8785 摘要、异步 job 关联、真实覆盖/重叠/漏铺/越界、G0 seed 恢复追溯及共用 API。合同 CI 49515298081 PASS；同端自审及阶段放行记录 `development/records/G1-FINAL-ACCEPTANCE-20261215.md`；无核心、冻结原图或产品总纲改动。
- G2 #61 由 Codex 主责；APP-01 #62 由 WorkBuddy 承担独立应用原型/适配，普通并行产品写入仍 HOLD。尚未正式安装/视觉/施工交付。


All notable repository changes are recorded here. This log distinguishes repository governance changes from software releases.

## 2026-12-15 — Governance CI: scope `governance` context to pull_request only
- `.github/workflows/governance.yml` 的 `on` 由 `[push, pull_request, workflow_dispatch]` 改为
  `[pull_request, workflow_dispatch]`：main 分支保护要求的 `governance` status context 现在只由
  pull_request 事件产生，push 事件不再触发该 workflow。
- 根因：push 那遍以 `github.event.before` 作 `ATTRIBUTION_BASE`，会把 G0 集成栈里 7 份格式修正
  过的署名日志误判为「修改历史日志」而失败；pull_request 那遍以 PR base 为基准则通过。
- 采用交接文档路线 A，不改写历史提交、不放宽 `tools/verify_attribution.py` 规则（该护栏保留）。
- 目的：解除 PR #58（`feature/g0-attribution-fix` → `main`）的唯一阻塞项，使 G0 合入 main。

## 2026-12-15 — NSS-NATURAL-SEAM-QUALITY-001 修订：曲率规则落到选形层，交汇点不再移动
- 生成路径删除"移动交汇点"与"分级交汇点修复"两段（总纲 6.3.1 禁止移动交汇点）。
- 候选集合删除裸弦（两点直线）候选；肩形变体的两节点之间由直段改为切线连续曲线。
- 候选评分新增三项：有效边数、节点间距、原料验算（1170×570），曲率门仍为硬门。
- 已验收 15 例回归：曲率违规 89 → 0，节点审计 15/15 通过，分块数量与布局不变。
- 新建生成 15 例：纯直线 0、长直段 0、弯深低于风格范围 0、节点审计 15/15、净板 3 块
  （锁定引擎基线 2 块）。
- 如实记录：60 条缝掰弯后有效边计数达 9（分级带 5–8），净板阻断 1 → 4；按总纲
  "不得为保住计数而放弃掰弯，也不得擅自放宽既有门槛"执行，口径待项目负责人裁定。

## 2026-12-15 — NSS-NATURAL-SEAM-QUALITY-001 补充：按项目负责人裁定收敛修复方式
- 项目负责人裁定：产品侧补丁并入源码树，0.8.6-dev 直接放弃，主线只保留五风格候选引擎。
- 修复只做形状微调：删除协调层里的"移动交汇点"手段，不重新分配砖块，弯深取自各风格意向图统计。
- 已验收 15 例回归：内部纯直线缝 16 → 0，明显长直段 64 → 0，弯深低于风格范围 16 → 0，节点审计 15/15 通过，分块与布局未变。
- 代价与待裁定：60 条缝掰弯后对应石材有效边计数达 9（门槛 5–8），4 例各有 1–2 块不再满足历史净板 1170×570 试算值，已如实记录。

## 2026-12-15 — NSS-NATURAL-SEAM-QUALITY-001: 内部共享分缝自然曲率统一质量规则
- 定位并修复内部共享分缝退化为纯直线与长直段的真实根因：五风格引擎共享缝候选集合含裸弦候选、肩形候选两节点之间为直线、生成路径无任何曲率质量门；0.8.6-dev 产品包共享缝整形被否决后静默退回直线脚手架。
- 新增公共共享接缝曲率质量门（阈值由五张登记原始意向图标定）与共享缝协调层修复，新增 12 项自动化测试。
- 五风格固定回归：已验收 15 例违规 89 → 54，节点审计与分级硬门 15/15 通过；新建 15 例纯直线、长直段、低于风格弯深全部为 0。
- 0.8.6-dev 参考风格落盘 DXF：纯直线缝 270 → 0，长直段 42 → 0；AutoCAD 2024 实测回读一致。
- 总纲 V2.0 增补 6.3.1 内部共享分缝自然曲率公共规则；余 23 条缝与既有 5–8 有效边门槛的冲突待裁定。

## 2026-12-12 — Repository governance bootstrap
- Added multi-agent contribution and synchronization rules.
- Added a task board for full project migration and source-baseline reconciliation.
- Added a truthful current-version pointer; no software release was created.
- Added explicit public-repository security rules.
- Source code, complete history, and original reference-image migration remain pending verification.


## 2026-12-12 — V2.0 development roadmap and acceptance gates
- Added `governance/DEVELOPMENT-ROADMAP-AND-ACCEPTANCE-GATES.md` defining Phase 0–5 and mandatory G0–G5 HOLD points.
- Added append-only `governance/ACCEPTANCE-LOG.md`; all gates currently NOT VERIFIED/BLOCKED pending evidence.
- Updated `AGENTS.md` and `TASK-BOARD.md` to require chief technical acceptance before phase advancement.
- Opened G0 baseline recovery Issue #6; no source baseline has been promoted.


## 2026-12-12 — Startup self-audit corrections
- Expanded development plan to G0–G6 and added complete V2.0 chapter traceability.
- Added DECISIONS.md and explicit open technical decisions; documented V2.0 cancellation of seamless base-unit generation.
- Reconciled CURRENT-VERSION.json and README with the 0.8.6-dev checkpoint and the fact that main still lacks application source/tests/build workflow.
- Updated three-endpoint sync rules to single-writer, Issue/branch/PR handoff; no automatic live sync is claimed.
- Opened Issue #7 for main protection, governance CI and three-endpoint smoke test. Branch protection is NOT VERIFIED (API permission denied); repository rulesets list returned empty.
- Updated G0 Issue #6 to verify the exact 0.8.6-dev source/wheel hashes and audit Issue #1 findings before any source modification.


## 2026-12-12 — ABCDE source-byte verification update
- Recovered C/D/E original user-upload images from the canonical Library ZIP; independently verified package SHA-256, ZIP integrity, image dimensions and each image SHA-256.
- Re-extracted A/B originals from the 0.6.15 checkpoint; both exact hashes match approved project identities.
- Corrected the ABCDE register and project status: all five image identities are now hash-verified in their source packages, but none of the five binaries has yet been committed to GitHub.
- Confirmed 0.8.6-dev source archive/wheel remain absent from the Library folders and GitHub tree inspected; G0 requires recovery from the original development workspace or owner upload.


## 2026-12-12 原图与协同控制补齐

A–E原始二进制、SHA清单、唯一视觉基准规程、控制手册、记录/Issue/PR模板、治理CI已添加。MIG-004原图迁移待远端干净clone复核后记PASS；G0及软件验收不变。详细证据见development/records/REPO-20261212-Work.md。


## REPO-02 — 2026-12-12

统一当前原图/main/源码候选状态；修复任务依赖；新增身份锁、治理负向测试、链接及门禁状态检查、会话起步工具、端点登记与接续指令。无产品源码、原图和总纲内容改动；不放行G0。详见Issue #13及development/records/REPO-02-Work.md。


## REPO-03 — 2026-12-12

执行者：**ChatGPT Work**；开发端：**Work**；会话/任务：**REPO-03-Work-20261212**。
所有开发端更新强制新增署名日志，记录路径范围、起始SHA、Issue与验证，CI检查新增记录和覆盖范围；旧记录只追加纠正。详见development/updates/REPO-03-Work-01.json、Issue #15。


## REPO-04 — 2026-12-12

署名：ChatGPT Work / Work / REPO-04-Work-20261212。精确0.8.6源码ZIP和wheel恢复并核验，纳入只读审计区；固定通用启动提示词、动态任务入口、无上下文接手及中断恢复协议。候选功能测试缺pytest未执行，G0未放行。Issue #17。


## REF-A-02 — 2026-12-12

署名：ChatGPT Work / Work / REF-A-02-Work-20261212。按用户明确指令将当前原始A图换为本轮上传image(10).webp，原字节保存；同步清单、固定身份锁、锁摘要、来源及交接。B–E/总纲/历史恢复包不变；旧A退役，旧学习与路由不自动适用于新A。Issue #19。


## REF-B-02 — 2026-12-12

署名ChatGPT Work / Work / REF-B-02-Work-20261212。按用户新上传图替换当前B原字节，同步清单、身份锁、校验器摘要、来源、预览、状态和交接。当前A及C–E/总纲/历史恢复包不变，旧B仅历史，新B学习与路由未验证。Issue #21。


## REPO-05 — 2026-12-12

署名ChatGPT Work / Work / REPO-05-Work-20261212。按用户要求更新固定通用提示词：所有开发成果保存到仓库，普通文件Git、大文件同仓库Releases或已批准LFS；本地仅临时工作区。同步控制/存储/交接/PR模板，要求成果位置、哈希与远端获取验证。Issue #23。


## 用户功能与使用验收范围（#28）

Codex 明确第二类验收包含全部软件功能与操作逻辑，更新开发规则和通用提示词。未改产品要求或实现。


## GOV-CRLF / GOV-STARTUP / GOV-PROTECT — 2026-12-13

署名：WorkBuddy / WorkBuddy Windows / NSS-WB-20261213-0047。

- 修复 Windows core.autocrlf=true 检出 CRLF 导致冻结身份锁与总纲哈希误报，新端起步检查恒失败（PR #30）。
- 修复 main 上一份使用 actor/session_instance 的署名日志使 `session_start.py` 崩溃，新端无法起步；改为别名兼容、坏日志降级记录（PR #31）。
- 配置并实测 main 分支保护：必须经 PR、必须通过 governance 检查、禁强推/禁删除、管理员同受约束；真实直推 main 被 GH006 拒绝（Issue #7）。
- 同步 PROJECT-STATE readiness.branch_protection=PASS、TASK-BOARD、BRANCH-PROTECTION-VERIFICATION 与交接入口。
- G0、源码基线、视觉、加工、施工图状态不变，均 NOT VERIFIED；本轮无产品源码改动。


## WIN-RUN — 2026-12-13

署名：WorkBuddy / WorkBuddy Windows / NSS-WB-20261213-0047。

- Windows 10 实机核验恢复候选：内置历史夹具可复现，种子/块数/拓扑/违规标记与归档一致，最大坐标偏差 2e-06 mm。
- 据此定位 #5 的“历史 A 几何摘要 FAIL”：为跨 shapely 版本 WKB 序列化差异，非几何回归；基线须锁版本并用容差比较。
- 当前 A-r2 自定义参考路径实测：6 m² 边界 240 秒超时无产出，CLI 单次最多跑 4 个完整生成配置；判定该路径当前不可用。
- 交付内置档案输出与参考图对照预览（明确标注非当前 A/B 验收基准）。
- 证据 development/records/WIN-RUN/；G0 与产品门状态不变。


## G0-CLOSURE — 2026-12-15

署名：WorkBuddy / WorkBuddy Windows / NSS-WB-20261215-G0-CLOSURE。

- 曲线与大样加入确定性 seed 恢复：失败 seed 在同一真实生成路径上按固定偏移重试，报告保留 requested_seed、effective_seed 与全部尝试；阈值、源图、风格和分级规则未改。
- 原剩余失败全部关闭：ellipse seed 23 → 24、concave_hole seed 23 → 22、120 m² seed 7 → 0、61.44 m² seed 999 → 1005；曲线固定集 48/48、大样 3 case 与施工 DXF 全通过。
- 本机 AutoCAD 2024 accoreconsole 回读 120 m² 施工 DXF：2939 实体、1 条闭合边界、2177 条开放共享缝、761 个唯一编号、图层色 4/251/7，与 ezdxf 审计一致。
- 全量回归通过：治理 29/29、拓扑 2/2、native/regions 10/10、junction 策略 6/6、曲线 5/5、大样 2 测试/3 case、锁定视觉基线 3/3、ABCDE seed 999 重生成 A–E 全通过。
- G0 完成标准 11 项全部 PASS，证据见 development/records/G0-CLOSURE/README.md；ABCDE 已验收视觉基线未改动。
