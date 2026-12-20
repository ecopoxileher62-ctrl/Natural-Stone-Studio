2026-12-19 Codex 按用户要求停止写入并交接 WorkBuddy。G5 暂停，优先荒料极限尺度、大小比例、B 生成和接缝控制。未发布新版。详见 [WorkBuddy 接手提示词](development/records/G4-CODEX/STYLE-B-1219/WORKBUDDY.md) 和 PR #100。

2026-12-20 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · G4-15、#95、草稿 PR #102。A 分缝偏差 157→138，DXF 与面积验收通过。BCDE 三荒料实测 11 组围合及面积通过，B 900×600 几何门失败，G5 暂停。[复现与交接](development/records/G4-CODEX/G4-15/HANDOFF.md)。

2026-12-20 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · G4-13、#95、草稿 PR #102。B 两种荒料实测减少 3/2 处分缝偏差，曲线孔洞 DXF 围合通过，ABCDE 三荒料诊断矩阵已留证；尚有质量失败。G5 暂停。[本轮交接](development/records/G4-CODEX/G4-13/HANDOFF.md)。

2026-12-20 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · G4-12、#95 / 草稿 PR #102，基线 11f1ace。恢复固定质量门，P/M/S 用最终面积验收。B 120㎡已完成生成和诊断 DXF 回读，仍有共享缝偏差。跨荒料矩阵待补齐，G5 暂停。[本轮交接及证据](development/records/G4-CODEX/REVIEW102/HANDOFF.md)。

2026-12-19 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · G4 五风格比例与方向修复 · #95、#74、PR #100。分支 codex/g4-style-1219，基线 WorkBuddy 0bd914b，试用源码 d1695c5，已发布 [v0.3.1-trial](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/tag/v0.3.1-trial)。[实测与失败记录](development/records/G4-CODEX/STYLE-1219/README.md) · [原图和工作台对照](development/records/G4-CODEX/STYLE-1219/COMPARE.md)。五风格各自完成 120㎡ 与南京第 9 区生成和 DXF 回读。面积分布更接近 G0，仍有分缝偏差，10 秒、视觉及施工未放行。技术自复核，未合入主干，原 #96 与 WorkBuddy 分支未改。Codex 完成本轮后停止源码写入，下一端核对 #95 和 PR #100 最新提交后登记单写，先检查 final/B 下 layout.json 中 112 处偏差的直段长度与两侧有效边。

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

> 2026-12-17 当前任务板：G0 #6 / #58/#59 PASS；G1 #44 / #60 PASS；G2 #61 技术门正式 PASS（PR #72，容差批准 v1.0 + 独立 120m² 基准真实运行 + 用户声明输入），active_gate=G3。G3 首个任务 G2-27 已合并（PR #73）；当前 G3-28 边界类别矩阵在执行中（Issue #74）。真实应用17/17，归档CI通过；下一操作见HANDOFF。

# 当前开发任务板

日期2026-12-12。GitHub Issue为领取与交接记录，表中角色不是已领取证明。仅G0开放；普通源码并行写入仍未放行。

| 任务 | Issue | 状态 | 下一行动 / 验收 |
|---|---|---|---|
| MIG-001 资产盘点 | #3 | PARTIAL | 默认分支固定快照索引及[历史缺口](migration/LIBRARY-INVENTORY-GAPS-2026-12-13.md)已有证据；待有 Library 权限的端领取并续查历史原件 |
| MIG-002 候选比较 | #5 | IN PROGRESS（Codex #25 持有写入权） | 审计矩阵已入库；Windows 实机证据已补（development/records/WIN-RUN，PR #33）：历史夹具几何等价、"历史A摘要FAIL"根因为跨shapely版本WKB序列化差异；当前A-r2自定义参考路径Windows超时不可用 |
| G0 唯一恢复基线 | #6 | PASS（技术门） | 11 项完成标准全部 PASS，见 `development/records/G0-CLOSURE/README.md`；总工验收与用户基线批准仍独立 |
| 内部共享分缝自然曲率公共规则 | #56 | PASS（技术门，待口径裁定） | 已验收 15 例：曲率违规 89→0，节点审计 15/15，分块未变；新建 15 例：纯直线/长直段/低于风格弯深全 0、节点审计 15/15；曲率规则已落到选形层，交汇点不再移动；余 60 条缝的 9 边口径与净板 1→4 待项目负责人裁定 |
| MIG-004 原图迁移 | #10 | PASS | 已合入main，5/5独立clone哈希通过，A/B独立上传位置链仍未核验 |
| MIG-005 应用源码集成 | #6 | READY FOR BASELINE APPROVAL | G0 技术门已 PASS；待总工/用户批准基线后单独开实施Issue，干净构建和回滚；不存在MIG-003依赖 |
| MIG-006 保护与真实多端同步 | #7 | PARTIAL | main保护已实测PASS（PR/直推拒绝证据见governance/BRANCH-PROTECTION-VERIFICATION.md）；治理CI已通过；三端独立接入仍未验证 |
| REPO-02 治理加固 | #13 | PASS（PR #14） | 校验反例、状态清理、端点登记和接续指令 |
| G1 架构与接口 | 待G0放行后建任务 | BLOCKED | 总工整体验收 |
| G2：G0→G1 Engine Port 桥接 | #61 | PASS（技术门，2026-12-17） | 九项生产容差批准 `NSS-G2-PRECISION-APPROVED` v1.0（未放宽）；独立 120m² 基准真实运行 PASS（761面/2177缝/119.9272m²，非历史 seed23 归档）；用户声明生产参数完整性 PASS，厂家认证独立仍 NOT VERIFIED 且不作为通用软件技术放行前置。`g2_release.evaluate_release` decision=PASS、blockers=[]。G2 软件范围关闭，不新开 G2 编号、不重复样板。 |
| G3 通用生成与几何 | #74（进行中） | IN PROGRESS | 第一版 Windows 实机试用包已交付（PR #80，Release v0.1.0-trial，资产 221358933 字节 / SHA-256 e61731b0…，远端下载校验一致并跑通八项真实自检）；多区域/多外轮廓 CAD 接入桌面区域拆分路径为 G3 后续； G2-27 多外轮廓已合并（PR #73）；G3-28 边界类别矩阵、G3-29 质量报告维度、G3-30 禁止形态族检测门已合并（PR #78）。矩阵实测：矩形/曲线/L形/U形/狭长五类在 120㎡×3 种子全通过；多凹角、树池孔洞、极端长宽比三类为真实引擎边界，失败证据与坐标已保留，交核心负责人裁定。G3 整门仍 NOT VERIFIED。 |
| G4 五图独立视觉 | #74（进行中） | IN PROGRESS | **用户实机反馈已修**：试用包上五风格雷同、大小均匀 —— 根因是 G4-02 的「拓扑缺陷优先排序」把整次容量求解丢掉（4/25 区丢分布）；改为尺寸优先、缺陷次序后五风格 CV 分得开，120 m² 基准面积离散 0.359→0.375（标准 0.391）。代价：未解析共享缝 15→25、部分区需更多种子尝试。 G4-01 五风格 120㎡ 正式样板已真实执行：A PASS（登记自已验收 basemark）、C PASS（860 块）、B/D 因 9 边石块 FAIL、E 因 3 处 near 四岔 + 16 处缝交叉 FAIL；已产出全图、局部细节与登记原图等比例对照，等待用户逐风格视觉判定。B/D 的 9 边已定位为真实几何不可行（非预算、非引擎 bug），交核心裁定。 |
| G5 加工与施工图 | #95 接续 | IN PROGRESS | 编号索引 + 大样 DXF + 施工图 DXF（0A/OF/0F）+ 统计 CSV 已实现并通过测试（`tests/application/test_fabrication.py` 9 项、`test_fabrication_ui.py` 4 项）；数据源是引擎真实结果，轮廓环由缝引用重建且面积与引擎存档**逐块零差**。**未做**：荒料套裁（只做用料估算）、XLSX/PDF 导出、施工放行。 |
| G6 完整软件发布 | #95 接续 | IN PROGRESS（技术侧完成，待用户发布批准） | Windows 试用包 **Release `v0.3.0-trial` 已发布**（212525954 字节 / SHA-256 6f9b0f05…54f0，远端重新下载核对一致，标签指向 59a28c26）；包内自带解释器实机自测八步全过。发布前修掉既有缺陷：应用项目多出的 `workspace` 字段一直被 G2 托管资产桥接拒绝，**应用侧真实生成路径此前一直打不开自己的项目包**。**仍待**：用户视觉与施工验收、正式（非试用）发布。 |

#1为生成器P0主缺陷记录，#2为同一问题的中文补充，不开两条独立修复线；均在G0核验实际源码后再决定实施任务。源码导入分支6d280abe实际仅3份文档，没有应用源码。

先在Issue记录端点、操作者、分支、起始SHA、允许路径、依赖及交接时间。没有源码的端点可做文档证据比较、治理检查或接入测试；不得从报告重造缺失源码。不得两个端点同时领取同一写入范围。

状态：OPEN可领取；IN PROGRESS有明确负责人；REVIEW提交证据；BLOCKED依赖未满足；PASS须有验收记录。当前机器状态见governance/PROJECT-STATE.json；它是证据索引，不能自动授权晋级。


REPO-03署名要求已合入PR #16；REPO-04通用接续与源码恢复见Issue #17。可执行任务与输入见development/NEXT-ACTIONS.json，领取前核查实时Issue/PR。恢复包已可取得，G0仍未通过。

2026-12-13，#6 / draft PR #43：B 五块原始小板哈希已锁定。真实生长前沿的两轮固定 A/B 小样均卡在首块大板超 8 边。完整 A/B 技术门和正式 120 m² 待验证。接续见 [前沿诊断](development/records/G0-PIN-CORNERS/frontier/README.md)。

2026-12-13，#6 / draft PR #43：A/B 首块 P 的固定前沿替代轮廓均为 7 边。B 原位锁板回归保住五板 WKB 和原邻接，大板与两块锁板仍超边。接续见 [连续共缝](development/records/G0-PIN-CORNERS/frontier/SEAM-CONSTRUCTION.md)。

2026-12-13，#6 / draft PR #43：A 保持已冻结三板，最好 12 块覆盖 5.3256 m²；B 自由侧候选尺寸合格、保原 WKB 和邻接，G011 仍 13 边。完整 A/B 及 120 m² 待验证。见 [固定小样](development/records/G0-PIN-CORNERS/frontier/FIXED-FILL.md)。

2026-12-13，#6 / draft PR #43：A 锁原三板，仅释放 P4/M8 的最好回放有 14 块合格板，未填 0.366819 m²。B 五板轮廓及邻接保留，G011 尺寸合格、有 11 边。整图硬门待验证。见 [局部重划](development/records/G0-PIN-CORNERS/frontier/LOCAL-JOINTS.md)。

2026-12-15，#6：G0 技术收尾 PASS。曲线固定集 48/48、大样 3 case 与施工 DXF 全通过；AutoCAD 2024 回读证据入库。G0 11 项完成标准全部 PASS，详见 [G0 收尾证据](development/records/G0-CLOSURE/README.md)。该结论不放行 G1–G6，也不代替总工整体验收或用户基线批准。


2026-12-16，G2-17 领取（ChatGPT / Chat）：PR #70 Draft，分支 `chatgpt/g2-core-20261216-r2`，起始 SHA `d52b2eeb3d65b3e2d0ae49727eb1b404b33490f2`。G2-16通用原生CAD读取/来源映射诊断已完成；G2-17目标是通用 managed DXF→冻结G0单次诊断生成→G1实际generation-result转换。先修复当前CI治理错误（NEXT-ACTIONS缺少必填inputs），再做一个非固定哈希托管DXF正向端到端样例及生产fail-closed负向回归。固定边界：A/seed43、按冻结G0密度派生count、1170×570仅诊断、单次调用90秒、不扫描seed、不改G0/G1冻结基线。当前尚未实现/运行通用生成，G2-17 NOT PASS；生产阻断及G3 BLOCKED保持不变。详见 `development/records/G2-CHATGPT/G2-17-GENERIC-GENERATE-AND-RESULT-RUNTIME.md`。


2026-12-16 G2-17 ARC managed-source one-shot: CI #49834115522 completed 173 G2 tests OK (1 optional skip), governance 30/30 OK; final attribution failed only because two new paths lacked a signed log. Artifact ZIP #17015883819 independently hash-audited (SHA-256 49ad17002644a9167c37d93618245d5d5aace734f1e83288315b8208e297cb9f). One actual managed G0 invocation: A/seed43/38 faces/90 shared seams/four-way 0/area error0/overlap9.31e-10; G1 topology PASS; chord max0.004945567mm; boundary movement0.004927760mm. ARC sample contains no hole, so G2-17 remains IN PROGRESS; next is one distinct managed HOLE sample, one hole, A/seed43/count39/net1170×570, one G0 call/90s/no retries. Production blockers unchanged.


2026-12-16 G2-17 DONE（仅软件诊断运行时范围）：通用managed source_cad→冻结G0单次生成→G1 v1.0实际结果转换，已通过ARC与含一个孔洞的HOLE两种独立托管SHA样例。最终CI #49835402064 SUCCESS：G2 173 tests OK（1可选跳过），G1 schema、治理、恢复完整性PASS，治理30/30，署名66日志/171路径PASS。ARC与HOLE两个Actions artifact已独立下载并核对run-manifest全部输出SHA。HOLE样例39块、87条共享缝、四岔0、650条来源映射、最大弦误差0.00473003mm、边界调整0.00472187mm；G0只调用一次。未来常规CI关闭one-shot重跑，负向fail-closed测试保留。生产仍NOT VERIFIED，G3 BLOCKED（seed23原始CAD、真实厂家荒料/厚度、九项生产容差批准仍缺）。


2026-12-16，G2-18（ChatGPT / Chat）：PR #70 Draft，分支 `chatgpt/g2-core-20261216-r2`。G2-17诊断运行时已完成，当前头部 CI #49836645233 SUCCESS。G2-18正在加固生产失败关闭回归：修复 G1 tolerancePolicy `version` 与 runtime 注册键字段不一致；使用有效 managed resolver 验证候选 tolerance 与 approved-but-unregistered tolerance 两个生产请求均在 G0调用前明确拒绝。仅两个负向测试、无新G0生成、无 one-shot 重放。详情见 `development/records/G2-CHATGPT/G2-18-PRODUCTION-FAIL-CLOSED-REGRESSION.md`。总体 G2生产仍NOT VERIFIED，G3 BLOCKED。


2026-12-16 G2-18 CI #854 失败诊断：候选容差生产拦截的 worker terminal 返回 G0_GENERATION_FAILED（期望 UNAPPROVED_TOLERANCE_POLICY），174项中1失败、4可选跳过。已增加直接 planner 断言与完整 terminal 诊断，不降低断言，不执行G0生成；等待一次修复验证 CI。报告见 development/records/G2-CHATGPT/G2-18-PRODUCTION-FAIL-CLOSED-REGRESSION.md。


2026-12-16 G2-18根因已确认：G1冻结 generation-request schema先于 planner拦截候选容差生产请求（SCHEMA_INVALID），原 worker将 ValueError误标为G0_GENERATION_FAILED。现修复为GENERATION_REQUEST_SCHEMA_INVALID并记录G0调用0；approved-but-unregistered继续由planner返回TOLERANCE_POLICY_NOT_REGISTERED。G1 schema不改，等待CI验证。


2026-12-16 G2-18 DONE / CI #856 PASS。软件侧fail-closed诊断门已通过；G2整体生产仍NOT VERIFIED，G3 BLOCKED。后续生产闭环必须等待seed23原始CAD、真实供应商规格bytes、host资产库绑定和九项容差正式批准，不得使用合成材料替代。


2026-12-17 G2-13D archive supplement: Codex handoff and M9-07 Stage4 archives independently SHA/ZIP verified (32 and 14 DXFs respectively); no seed23 source or vendor spec found. Two other identified archives remain raw-byte inaccessible. No new production evidence; G2 NOT VERIFIED, G3 BLOCKED.


2026-12-17 G2-21 PASS / G2-22 IN PROGRESS：G2-21 strict .nssproj bridge通过CI #865，15项专项测试全过。G2-22将项目包转换为G1请求并通过worker验证CAD边界/来源区间；仅诊断验证和生产负向拦截，不运行正向G0，不写APP-01分支。
