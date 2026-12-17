> 2026-12-17 当前任务板：G0 #6 / PR #58/#59 PASS；G1 #44 / PR #60 Engine Port v1.0 PASS；G2 #61 由 ChatGPT / Chat 直接执行，禁止重开形态研究/ABCDE生成。G2-20 worker process adapter 已PASS（CI #862：180 tests / 93.124s / 14 skips），G2-11/G2-17正向one-shot改为opt-in；G2-21严格 .nssproj → manifest-pinned G2 asset bundle已PASS（CI #865：195 tests / 114.650s / 14 skips，15项专项测试全过）；当前G2-22为 .nssproj → G1 request适配及worker原生CAD边界验证。APP-01 A1+A2源码在 `app/APP-01-a1-a2` / PR #66，尚未合并，Engine Port仍为Mock且保存/恢复审查问题未修；G2只读引用，不写APP路径。G2生产NOT VERIFIED，G3–G6不得提前放行。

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
| G2：G0→G1 Engine Port 桥接 | #61 | IN PROGRESS（G2-17通用managed CAD→G0→G1诊断PASS；G2-18生产fail-closed回归PASS；整体生产仍NOT VERIFIED） | G2-17已完成两个独立托管source_cad样例（ARC与one-hole HOLE），各调用冻结G0一次并转换G1 v1.0实际结果；G2-18 CI #49840376176 SUCCESS：174项G2测试170通过/4有意跳过，G1 schema、G2-11/G2-12固定诊断产物、G2-17归档证据、governance/recovery、治理30/30、署名70日志/176路径PASS。候选容差生产请求在G1 schema层明确拒绝为GENERATION_REQUEST_SCHEMA_INVALID；approved但未注册请求由planner拒绝为TOLERANCE_POLICY_NOT_REGISTERED；两者G0调用0。生产仍阻断：seed23原始CAD/same-run manifest未恢复、真实供应商规格原件/bytes缺失、生产host资产存储未接入、九项容差未正式批准；G2生产NOT VERIFIED，G3 BLOCKED。详情见G2-13F最终矩阵与G2-18报告。
| G3 通用生成与几何 | 待G2放行 | BLOCKED | 多边界、120m²及固定回归集 |
| G4 五图独立视觉 | 待G3放行 | BLOCKED | 逐图用户视觉批准 |
| G5 加工与施工图 | 待G4放行 | BLOCKED | 单块/批量加工、编号大样DXF统计一致 |
| G6 完整软件发布 | 待G5放行 | BLOCKED | 整体验收及用户发布批准 |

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
