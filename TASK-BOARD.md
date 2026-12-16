> 2026-12-15 当前任务板（覆盖下方历史快照）：G0 #6 已关闭 PASS；G1 #44 / PR #60 架构 PASS（合并后生效）；G2 #61 OPEN，Codex 主责数学模型/最小原型；APP-01 #62 OPEN，WorkBuddy 独立应用原型/Mock 及适配，正式并行产品写入仍 HOLD；G3–G6 依赖未通过。历史旧 P0/0.8.6 任务不重新领取。Issue #7 独立端点同步仍需证据。详见 development/NEXT-ACTIONS.json 与 development/records/G1-FINAL-ACCEPTANCE-20261215.md。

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
| G2 数学模型与原型 | 待G1放行 | BLOCKED | 总工整体验收 |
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

G2 #61 在 research/g2-codex-core 留有草稿检查点，接续命令见 [development/records/G2-CODEX-MODEL/README.md](development/records/G2-CODEX-MODEL/README.md)。

G2 #61 第二批双面共享缝研究见草稿 PR #63。WorkBuddy 先核对 [复验任务 #64](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/issues/64) 的固定 SHA、命令与允许路径。G2、G3 仍为 NOT VERIFIED。
