# 当前交接入口

日期2026-12-12；当前Gate和权限以governance/PROJECT-STATE.json及ACCEPTANCE-LOG为准。固定流程START-HERE.md，下一任务development/NEXT-ACTIONS.json，并核查对应Issue所有评论和开放PR。

## 当前材料与已完成项

- 原始A–E、完整总纲、视觉规程、控制手册、署名日志及治理CI已在main。
- 精确0.8.6源码ZIP和wheel已找回并纳入recovery/0.8.6只读恢复区；两包SHA/CRC、223/223源码清单、64/64包文件一致性通过。不依赖其他端私有存储。
- 原先source-import分支只有文档的结论仍成立，但实际恢复包现在已可取得，不能再让下一端重复找包。
- 当前G0未通过，恢复候选不是V2.0正式基线。正式源码集成、依赖锁、完整构建、GUI及五图视觉等尚未完成。

## 此前任务（最新进展见下方 G0-CX）

1. 执行BOOTSTRAP里的标准库核验；用NEXT-ACTIONS选择任务并先查看现有负责人。
2. 优先Issue #5：隔离解包已恢复候选，核验#1各P0条目，记录依赖与实际测试、复用/替换矩阵。不要在包里修产品代码，也不要沿用包内旧规则覆盖根目录总纲。
3. Issue #7可独立进行真实端点接入；main保护仍需管理员核验，不能把同端多clone说成三端通过。
4. 最后#6汇总G0建议交总工/用户审查，未放行不启动后续阶段。

本轮候选测试尝试因缺pytest未执行；原报告67通过不代表本轮通过。包内旧C/D命名素材不是当前批准C/D，视觉一律用仓库根references/originals。

结束会话必须按governance/CONTINUITY-PROTOCOL.md留下可执行快照、署名JSON和已推送分支/PR；没有保存到远端的工作不得声称交接完成。


## 2026-12-12 当前A图已由用户明确替换

A-r2-20261212：references/originals/A/REF-A-original.webp，SHA256 be5fdd0e020b0efdae0ac217a2d3fe7cf11ced568c83d04f2cf8da9cd729cc52，60580字节，1875×839；来源为用户本轮image(10).webp。旧A e3b1ce08d19577bde1c3191cf3148ec1bba0d825c20dbdd7fefa667c17736f32仅供历史，不能继续作为当前对照图。新A的学习/profile/缓存/路由及视觉指标必须重新核验，历史候选报告不代表新A效果。B–E、产品总纲和不可变源码恢复包不变。完整来源与影响见references/A/REFERENCE-CHANGE-20261212.md，Issue #19。


## 2026-12-12 当前B图已由用户明确替换

B-r2-20261212：references/originals/B/REF-B-original.webp，SHA256 b0d1d9787763bc02966dd958c4c178f46a91b864f63fcd876a5af6bdaad20416，31690字节，1254×1254；来源用户本轮image(20261212-154800).webp。旧B 5a900728e55d981626422f03b34c6a27037db29f9d5cad369227a4ca6ef45113仅供历史追溯；新B学习/profile/缓存/路由及视觉指标须重新核验。当前A-r2、C–E、总纲和历史恢复原包不变。完整来源与影响见references/B/REFERENCE-CHANGE-20261212.md（Issue #21）。


## REPO-05 全成果仓库交付

用户要求全部开发成果保存到仓库，已更新固定提示词和存储/交接规则。本地仅临时工作区，无关聊天不用入库，有效需求/决定必须整理。大成果使用同仓库Releases或已批准LFS并提交可获取清单；不得依赖独占本地成果或外部私有包。Issue #23，详见STORAGE-AND-ASSET-POLICY.md。新端仍使用同一START-HERE入口。

## 2026-12-12 G0-CX 审计更新

Codex / Codex Cloud / G0-CX-297682a3，#5 只读审计（关联 #1、#6）。两环境各 50/51 通过，历史 A 几何摘要 FAIL；另复现 CLI 检查函数 style_id 未定义。当前 A-r2、B-r2 无内置匹配，未审批被拒。G0 NOT VERIFIED，未修产品。

此前缺 pytest 为旧环境记录。先查看 #5 最新交接、PR 和[审计证据](development/records/G0-CX/README.md)，再执行 `bash development/records/G0-CX/run.sh` 复现失败。历史原包比较仍依赖 #3。


## 2026-12-12 固定环境追加验证

Codex / Codex Cloud / G0-CX-verified-20261212，#5 / PR #25。NumPy 2.2.6 固定审计环境重点51项及追加入口/形态测试通过，详见 development/records/G0-CX-verified。旧失败记录保留，CLI 未定义 style_id 独立异常未修复。G0未放行，下一步 #6 总工复核恢复与复用边界。


## 2026-12-12 固定环境追加验证

Codex / Codex Cloud / G0-CX-verified-20261212，#5 / #6 / PR #25。固定 NumPy 2.2.6，其他依赖沿用 G0-CX/requirements.txt。['============================= 51 passed in 12.29s ==============================', '============================== 13 passed in 1.00s ==============================']。实际日志本目录，恢复原包未改。CLI 的 _inspect_candidate 引用未定义 style_id 仍未修复，完整CLI生成未验收。建议放行后显式传递解析身份，修改两调用点并回归40块边界。G0仍 NOT VERIFIED。下一步 #6 复核恢复检查点及复用边界，#3历史原件和#7真实多端保护仍缺证据。写入权释放、最终提交及远端获取见#5。回滚通过新署名更正。 证据 development/records/G0-CX-verified。


## CLI-FIX 隔离候选修复

Codex / CLI-FIX-20261212，#5/#1，PR #25。显式传递检查风格参数，tools/prepare_candidate.py 可从原包建立修复候选；补丁和实际测试见 development/records/CLI-FIX。未晋升活动引擎。下一步复核完整CLI当前图生成。

## 用户验收职责澄清（#28）

Codex / Codex Cloud / UX-SCOPE-20261212。用户负责视觉效果与软件全部功能、操作流程和使用逻辑的实际试用验收，施工交付属于该范围。技术实现和测试由开发端负责。详见 governance/COST-AND-AUTONOMY.md。下一端按该职责提供可试功能块。文档更新，不代表任何功能已实现或验收。
