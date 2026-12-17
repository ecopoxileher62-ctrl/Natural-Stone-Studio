# G2 收尾：桌面真实诊断接入

ChatGPT / Chat / G2-CLOSE-APP-20261217。Issue #61/#62；G2 PR #70；APP PR #66 原作者 WorkBuddy 源码 815342e25663b4567033a1793e0da497a4ec8002。集成分支 chatgpt/g2-app-integration-20261217，基线 4f954244d40e559bf16841984e857e7221a72f75。两原分支不写、G0/G1 不修改。G2-26 最终 CI 49958840662 SUCCESS。

本批次方案：复用应用源码，真实生成入口保存完整项目快照，使用 NSSProjectAssetBundle 的原始资产哈希及 manifest pin，通过现有 G2WorkerProcessAdapter 调用核心并显示实际 CAD，导出同一 DXF；不展示模拟布局。处理 #62 已发现的保存最终替换失败丢旧文件、自动保存未带新资产、清单完整性问题。原生单区域预览按同一 G2 chord policy 转换，原始 CAD 不变。失败保留明确信息。旧 JSON 恢复点保留，不自动迁移。正式加工/设计/交付信息均 NOT VERIFIED。

实验上限：假设现有项目适配器可从桌面输入走通真实核心。仅一个既有 managed hole 诊断源、当前登记 B 原图、seed44、净料1180×580，最多一次原生执行（worker deadline 90s，UI 等待125s），禁止 seed/参数扫描。成功判据：真实项目快照经严格 bundle 验证、实际 G1 完成且一个真实调用、DXF readback 共享缝计数一致、界面显示并启用真实 DXF 导出；失败原状保留，无重试。不属于 120m² 正式视觉、供应商/公差批准或产品交付验收；需正式验收时仍不得省略。基线回归已通过，此次针对应用修改运行应用测试及一次样本，不重放 G2 旧测试。

实际验证：7 个改动 Python 文件 AST PASS；本环境没有 PySide6/Shapely/rfc8785，尚未真实运行 GUI/worker。CI 以指定提交标题启用 one-shot，归档项目/实际 CAD/截图或错误。CI 结果待回填。G3 BLOCKED，未变更权限；同一源多外轮廓、正式施工功能、生产公差、供应商原始证据、正式120m²仍未验收。无需用户技术审批。

CI #878 run 49960630691 at 8fad210005be1353de20183c08f16e9e64dac015: G1 schema PASS; 17 app tests, 15 passed, one Qt module skipped and one import error (libEGL.so.1 missing). No actual UI entry or G0 invocation; artifact upload had no files. Persistence regressions passed. Correct runner OS dependencies; same one-shot initial sample still unexecuted (max one native invocation, no parameter/seed change).

## 实际结果（收尾批次一）
CI #879 run 49960831941 SUCCESS on cdea7137c10106181b8b574461663c7b0607730d; application 17/17 PASS (including actual GUI invocation and prior A1/A2 UI), G1 schemas/governance/recovery/named attribution PASS, governance 30/30. Actual desktop project snapshot with registered B-r2 original SHA b0d1d9787763bc02966dd958c4c178f46a91b864f63fcd876a5af6bdaad20416 and explicit managed diagnostic hole CAD source SHA 86a1c8301abfeb6a1576aa42ba5174b88921bb160f1cfc674a3822a9dc07316f, B/44 net1180×580, one actual invocation, native 1.745s, 26 faces, 55 shared seams, 6.097361m², 2 native boundary entities, CAD delta/overlap/area error 0, four-way 0, source span and native reevaluation PASS, max chord error 0.009492888mm below unchanged 0.01mm candidate. G1 diagnostics completed and DXF readback with 55 seams PASS. 17 batch/child output hashes plus 2 input original asset hashes verified locally. Grade P0%, M93.854%, S6.146%, not target. Actual screenshot captured by offscreen GUI; runner lacks Chinese glyph font, no image editing, not representative of Windows UI text. Not formal 120m² or production/visual/installation acceptance.

### 永久证据（实际原始运行，不重放）
- development/records/G2-CHATGPT/G2-CLOSE-APP-real-evidence.zip — 881933 bytes, SHA-256 d0852fa90e899a4b2e3612aa509344dccaf89aedda194ec0ccb3cb0335d3234c, Git blob 6304763a02e73ee969de581badcc64682921bee4, CI artifact 17074011416，关联运行 commit cdea7137c10106181b8b574461663c7b0607730d；含 26 文件及全部原始项目、源 CAD、运行材料、报告、原生 CAD、实际截图。
- development/records/G2-CHATGPT/G2-CLOSE-APP-actual-workspace.png — 95508 bytes, SHA-256 6786f085830cf3b968da82d5ba897e97817bc41dcef8200549fd839265804df6, Git blob 9c058afebc025a63b33c4abf96aac4fabf3d07de。
- development/records/G2-CHATGPT/G2-CLOSE-APP-actual-network.dxf — 59504 bytes, SHA-256 9f41c4ed2c52e2f73e0d6cf20980bc32d20046544d5d08dec69c3a478d7e8ad1, Git blob 0af137ef45d61cf2ecfd98c6ea3037d485dbb88f。
- development/records/G2-CHATGPT/G2-CLOSE-APP-actual-input.nssproj — 77890 bytes, SHA-256 655c5e06da971dbca6b8e007d96adea64ffae505c434b602c96ab53f4a09abb2, Git blob 64daddd3ace293b2f042ef75c4b13fd7eb146932。
- development/records/G2-CHATGPT/G2-CLOSE-APP-batch-manifest.json — 1214 bytes, SHA-256 bb22b96f3d7267452abf1eb40232b0b9a8db2f8601092bc48dbe8c8481aca711, Git blob 865f15b1e7f55ecf6b317991435056fd28d2f35f。

结论：应用→真实 G2 工作者→实际 CAD 的限定诊断链路完成。保留正式生产阻断项及 G3 未放行；不再新增 G2 编号。下一批集中整理技术结论、确定生产证据闭合路线并仅做必要未通过项。本次不申请用户技术审批。PR #71 draft，不合并或覆盖其他分支；远端写入权在记录后释放。

## 收尾批次二：统一集成与范围冻结
2026-12-17，ChatGPT / Chat / G2-CLOSE-FINAL-20261217，#61/#71；main 3843e577d1f578499cb5b7d0bf409ffe37a431a3；本轮基线 6608049c4c70369cedb0d4b946947b9a44d98092。G2 limited software implementation and actual desktop diagnostic integration verified; freeze this development scope instead of adding numbered rounds. G2 production gate NOT VERIFIED and G3 BLOCKED according to roadmap Phase 2: no exact historical seed23 input CAD/same-run manifest, no genuine supplier original document and authorized production evidence binding, nine tolerances not production-approved, and no true production execution. Existing app-managed source/style manifest pin is verified; supplier-binding remains incomplete. Do not substitute fabricated records, change frozen G0/G1, register unsupported tolerance, or conflate the 6.097361m² sample with formal 120m². G2-27 multi-outer deferred to G3. Current verified core CI 49958840662, real app CI 49960831941 and evidence-only CI 49961505544 all SUCCESS, actual app 17/17. Consolidate reviewed diagnostic candidate against main with PR #71; no new generator execution. #70 history reproduced in #71, #66 original branch untouched. No production release or G3 permission.
生产闭环只处理实际缺口：① 保留 seed23 历史来源缺件，停止无新线索的重复搜档；仅接收原输入CAD及同次运行清单，任何新的独立120m²基准必须单独登记并真实运行，绝不冒充seed23。② 取得真实供应商原件与用户实际荒料规格/高度/厚度/净尺寸/锯缝和余量等，绑定到可信主机资产库；不猜填。③ 开发端用已有证据及必要的新边界/生产规模证据完成九项容差、实际生产运行与失败语义，只有证据足够才批准。资料齐备后只做针对缺项的一次集中验证，G2正式技术门PASS再进入G3；G3/G4正式120m²及后续产品硬门仍不能省略。
归档CI #880 49961505544 实际 SUCCESS，治理、恢复、署名通过；未重复G2或应用真实样板。此批不改算法、代码、依赖、既有样本或冻结资产；合并候选不等于生产放行。已知限制：本地仅连接器，无新增原生运行；原生产接口仍未放行；不提供估算消耗数字。写入权释放，最终是否合并以 PR #71 远端状态为准。
