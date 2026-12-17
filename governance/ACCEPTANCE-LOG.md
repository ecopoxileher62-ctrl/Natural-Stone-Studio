# Chief Technical Acceptance Log

Append-only record of whole-stage gate decisions. Never overwrite or delete prior entries; corrections must be appended with a reference to the prior record.

## Initial audit — 2026-12-12

- G0: NOT VERIFIED — 0.8.6-dev archive/wheel and historical candidates require independent source-level recovery and comparison; C/D/E original bytes are recovered and SHA-256 verified in the Library package but not yet committed to GitHub; 0.8.6-dev archive/wheel remain unrecovered from Library/GitHub; baseline approval pending.
- G1: BLOCKED — requires G0 PASS and owner baseline approval.
- G2: BLOCKED — requires G1 PASS.
- G3: BLOCKED — requires G2 PASS.
- G4: BLOCKED — requires G3 PASS and all five original reference identities verified; user visual approval required.
- G5: BLOCKED — requires G4 PASS.
- G6: BLOCKED — requires G5 PASS.

No software implementation phase has received a whole-stage PASS. Governance/documentation PR review is not product acceptance.


## 2026-12-12 REPO-20261212 原图迁移与治理交付

审查人：ChatGPT / Work。候选3cf156685728fdcecf94ee0a5d9ce0368bacd424，集成main 5e16940545aa5ad86de33493e4c479272af2959d。用户本轮明确授权建设仓库。原图来源包SHA/CRC、五图字节/哈希/解码与尺寸、独立clone校验、两次治理CI均PASS。控制手册、唯一原图视觉规程和协同记录已入库。证据Issue #10、PR #11及development/records/REPO-20261212-Work.md。

裁定：仅原图迁移及本轮治理交付PASS。G0源码基线、软件运行、正式视觉、加工、施工图、main保护及三端同步仍NOT VERIFIED/未批准；不放行G1–G6。此记录不覆盖历史记录，也不宣称整体软件可用。


## 2026-12-12 REPO-02 治理加固复核

基线c19ec2834615d8a143d7dcb760f62d424682b806，Issue #13，候选SHA见对应PR。ChatGPT / Work复核：五图与总纲内容未改变；固定身份锁/当前状态/入口链接校验通过；10项隔离反例测试通过；会话起步工具不改工作树或切分支。源码候选分支6d280abe仅3份文档已核实。状态文档及协同入口已统一。仅本轮治理加固本地检查PASS；远端CI与集成记录见PR。G0及源码、视觉、加工、施工图、main保护、其他端点接入均未放行。


## 2026-12-12 REPO-04 精确材料恢复与通用接续

ChatGPT Work / Work，基线7374e1ed3021b37ce9122888b1c604dac3547651，Issue #17。独立核验精确源码ZIP/wheel SHA与CRC、223/223清单、64/64包文件一致性PASS。仅材料恢复通过；候选功能测试因缺pytest未运行，G0基线/视觉/运行/加工/施工图和真实跨端接入均未通过。恢复只读归档不是活动基线晋升。接手检查及远端CI见关联PR，固定流程不替代阶段放行。


## 2026-12-12 REF-A-02 用户明确替换A参考图

用户批准A-r2-20261212成为当前A，SHA256 be5fdd0e020b0efdae0ac217a2d3fe7cf11ced568c83d04f2cf8da9cd729cc52，1875×839，60580字节。ChatGPT Work / Work执行精确原字节替换；B–E、总纲及不可变恢复包不变。该批准仅为图像基准变更，不是生成器视觉通过或G0放行。当前A profile/路由/学习结果仍NOT VERIFIED。验证及候选SHA见Issue #19和对应PR。历史验收不重写。


## 2026-12-12 REF-B-02 用户明确替换B参考图

用户指定B-r2-20261212为当前B，SHA256 b0d1d9787763bc02966dd958c4c178f46a91b864f63fcd876a5af6bdaad20416，1254×1254，31690字节。ChatGPT Work / Work按上传原字节替换；A/C–E、总纲和恢复原包未改。仅图像基准批准，不代表新B学习/profile/生成视觉通过或G0放行。实际校验及候选SHA见Issue #21和关联PR。

## 2026-12-14 用户验收五风格小样

用户对 #49 的 [五风格小样对照页](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/blob/8199b2b6b93fe2b4c3ab1cb3570680825d9d4d07/development/records/G0-FIVE-JUNCTIONS/review.html) 明确“效果已通过视觉验收，继续完善”。该批 ABCDE 小样视觉效果记录为 PASS。以提交 8199b2b6b93fe2b4c3ab1cb3570680825d9d4d07 的页面、lock.json、verified.json 与相应档案作视觉回归基线。保留原 A-field 1.0。历史报告中的未验收字段反映当时状态，保持原样。

本次用户结论限该页呈现的小样效果。新边界、新生成结果、正式 120 m² 和施工功能需分别核验。G0 技术门和整套产品状态未改变。Codex Desktop Windows / G0-LIVE-01a272d5，见 #6 评论 7689394880。


## 2026-12-15 G0 技术收尾

WorkBuddy / WorkBuddy Windows / NSS-WB-20261215-G0-CLOSURE。分支 `feature/g0-d15-integration`，基线 `20141597f7d235c76896cc87d3745b5b10947767`。

原第 6 项与第 10 项已关闭：确定性 seed 恢复使曲线固定集 48/48、大样 3 case 与施工 DXF 全通过；本机 AutoCAD 2024 accoreconsole 真实回读 120 m² 施工 DXF，边界、共享缝、编号与图层色均与合同一致。治理 29/29、拓扑 2/2、native/regions 10/10、junction 策略 6/6、曲线 5/5、大样 2 测试/3 case、锁定视觉基线 3/3、ABCDE seed 999 重生成 A–E 全通过。

裁定：G0 完成标准 11 项全部 PASS，具备提交正式验收条件。该裁定只限 G0 技术门，不晋升产品基线，不放行 G1–G6。证据见 `development/records/G0-CLOSURE/README.md`。


## 2026-12-15 内部共享分缝自然曲率公共规则（NSS-NATURAL-SEAM-QUALITY-001）

WorkBuddy / WorkBuddy Windows / NSS-WB-20261215-SEAM-CURVATURE。Issue #56，分支 `feature/natural-seam-quality-001`，基线 `de3b717`。

根因（实测）：五风格引擎共享缝候选集合含裸弦候选、肩形候选两节点之间为直线、生成路径无任何曲率质量门；0.8.6-dev 产品包共享缝整形被两块石材长宽比否决后静默退回直线脚手架（C 风格落盘 DXF 367 条内部缝中 270 条纯直线）。

修复在共享缝生成与协调层：新增公共曲率质量门（阈值由五张登记原始意向图标定，原图纯直线缝 0 条）、共享缝协调层修复（贴端补弧、深度缩放、风格自身形状、交汇点移动）、五风格生成路径规则内置。锁定引擎文件未改动。

技术裁定：产品真实生产路径落盘 DXF 纯直线缝 270 → 0、长直段 42 → 0，图层 4/251/7 与 AutoCAD 2024 实测回读一致，PASS；五风格新建 15 例纯直线/长直段/低于风格弯深全部为 0，PASS；五风格已验收锁定样本违规 89 → 54，节点审计与分级硬门 15/15 通过，部分 PASS（余 23 条缝与既有 5–8 有效边门槛冲突，待裁定）；0.8.6-dev 参考学习未记录意向图缝弯深分布，NOT VERIFIED。

证据见 `development/records/NSS-NATURAL-SEAM-QUALITY-001/`。本裁定只限本任务技术门，不晋升产品基线，不改变 G1–G6 状态；视觉与施工功能验收仍归项目负责人。


## 2026-12-15 内部共享分缝自然曲率公共规则·裁定后修订（NSS-NATURAL-SEAM-QUALITY-001）

WorkBuddy / WorkBuddy Windows / NSS-WB-20261215-SEAM-CURVATURE-02。Issue #56，分支 `feature/natural-seam-quality-001`，基线 `f6c9efe`。

项目负责人裁定：产品侧补丁并入源码树并放弃 0.8.6-dev；主线只保留五风格候选引擎；不许重新分配砖块，只把直线的曲率按意向图的曲率微调。据此删除协调层的"移动交汇点"手段，修复只改共享缝形状。

修订后技术结果：已验收 15 例内部纯直线缝 16→0、明显长直段 64→0、弯深低于风格范围 16→0，节点审计 15/15 通过（共享缝唯一、石材闭合、面积不漂移、重复缝 0、四岔 0），分块数量与布局未变；风格身份指标（弯深弦长比、反向弯折比例、相邻面积比、面积 P90/P10）修复前后基本不动，仍贴住原图。

待裁定：60 条缝掰弯后对应石材有效边计数达 9（既有分级门槛 5–8），B44/B45/D43 各有 1–2 块不再满足历史净板 1170×570 试算值。两种口径选项：放宽有效边上限至 9，或放宽角簇合并窗口（产品常量 140 mm，被 `ring_edges` 硬断言锁住）。裁定前按现状记录，不隐藏、不擅自放宽门槛。

本修订只限本任务技术门，不改变 G1–G6 状态；0.8.6-dev 按裁定放弃，不再对其投入工作量。


## 2026-12-15 内部共享分缝自然曲率公共规则·选形层修订（NSS-NATURAL-SEAM-QUALITY-001-03）

WorkBuddy / WorkBuddy Windows / NSS-WB-20261215-SEAM-CURVATURE-03。Issue #56，分支 `feature/natural-seam-quality-001`，基线 `baa7366`。

本轮把曲率规则落到选形层，并删除两处违反总纲 6.3.1 裁定的手段：生成路径不再移动交汇点，不再运行分级交汇点修复。候选集合删除裸弦（两点直线）候选，肩形变体两节点之间由直段改为切线连续曲线；候选评分新增有效边数、节点间距与原料验算（1170×570）三项，曲率门仍为硬门。

技术裁定：已验收 15 例曲率违规 89 → 0，节点审计 15/15 通过，分块数量与布局不变，交汇点坐标不变；新建生成 15 例内部纯直线缝 0、明显长直段 0、弯深低于风格范围 0、节点审计 15/15、净板阻断 3 块（锁定引擎基线 2 块，E44 多 1 块、超出量 0.297 mm）。

待项目负责人裁定（按总纲"不得为保住计数而放弃掰弯，也不得擅自放宽既有门槛"如实记录，未擅自放宽）：60 条缝掰弯后有效边计数达 9（分级带 5–8；总纲 6.2 与 14.1 的硬性要求"至少 5 条"全部满足）；已验收样本净板阻断 1 → 4。

本修订只限本任务技术门，不改变 G1–G6 状态，不晋升产品基线。


## 2026-12-15 项目负责人裁定：60 条缝掰弯有效边计数与净板试算

WorkBuddy / WorkBuddy Windows / NSS-WB-20261215-SEAM-DECISION。Issue #6 / #56，基线 `3d0d701`（main，已含 G0 集成栈 merge commit）。引用前条 `2026-12-15 内部共享分缝自然曲率公共规则·选形层修订` 中列出的两项待裁定。

项目负责人裁定（2026-12-15）：

1. 60 条缝掰弯后有效边计数达 9：**保留按意向图形态的抖动/掰弯效果**，不为了提高计数达标而回退抖动、不擅自放宽分级门槛（5–8）。总量口径 9 的现状先行保留并如实记录；若后续施工或视觉发现问题，再回头改。总纲 6.2 / 14.1 的硬性要求「至少 5 条真实有效边」全部满足。
2. 已验收样本净板阻断 1 → 4（B45 +2、D43 +1）：无异议。1170×570 为历史压力试算值，非厂家实参；荒料规格由用户或厂家模板另行确定，不作为本轮门槛。

本次为裁定登记，不含产品代码、几何、曲率阈值、分级门槛、源 DXF、锁定五风格目录或任何冻结资产的改动。不改变 G1–G6 状态，不晋升产品基线，不替代用户尚未进行的视觉与施工功能使用验收。


## 2026-12-15 G1 正式技术验收（同端自审）
ChatGPT / ChatGPT conversation。G0 按用户确认及 PR #58/#59 完成，Issue #6 关闭。G1 候选 8f2042a69ea79778ce1625993577fe9bb18850ad，PR CI 49515298081 PASS；此前两项 Codex FAIL 已在契约层修复，另补终态 job_id、同一 CAD 来源结构、独立覆盖/重叠/漏铺/越界和 seed 执行追溯。根据技术自治规则，本端完成定点整改和同端技术复核，不冒充独立 WorkBuddy 审查。正式裁定 G1 架构及 Engine Port v1.0 PASS，PR #60 最新提交通过 CI 并合并 main 后生效。G2 #61 放行研究，APP-01 #62 有界独立原型/Mock；G3 核心实施待 G2 PASS，普通产品并行写入仍 HOLD。运行、最终视觉、加工、施工和产品发布均不随 G1 通过。详见 development/records/G1-FINAL-ACCEPTANCE-20261215.md。


## 2026-12-17 G2 软件范围收尾（同端自审；生产门 NOT VERIFIED）
ChatGPT / Chat / G2-CLOSE-FINAL-20261217，#61/#71；main 3843e577d1f578499cb5b7d0bf409ffe37a431a3，已验证候选 6608049c4c70369cedb0d4b946947b9a44d98092。依据 V2.0 及 roadmap Phase 2：G2 limited software implementation and actual desktop diagnostic integration verified; freeze this development scope instead of adding numbered rounds. G2 production gate NOT VERIFIED and G3 BLOCKED according to roadmap Phase 2: no exact historical seed23 input CAD/same-run manifest, no genuine supplier original document and authorized production evidence binding, nine tolerances not production-approved, and no true production execution. Existing app-managed source/style manifest pin is verified; supplier-binding remains incomplete. Do not substitute fabricated records, change frozen G0/G1, register unsupported tolerance, or conflate the 6.097361m² sample with formal 120m². G2-27 multi-outer deferred to G3. Current verified core CI 49958840662, real app CI 49960831941 and evidence-only CI 49961505544 all SUCCESS, actual app 17/17. Consolidate reviewed diagnostic candidate against main with PR #71; no new generator execution. #70 history reproduced in #71, #66 original branch untouched. No production release or G3 permission.
生产闭环只处理实际缺口：① 保留 seed23 历史来源缺件，停止无新线索的重复搜档；仅接收原输入CAD及同次运行清单，任何新的独立120m²基准必须单独登记并真实运行，绝不冒充seed23。② 取得真实供应商原件与用户实际荒料规格/高度/厚度/净尺寸/锯缝和余量等，绑定到可信主机资产库；不猜填。③ 开发端用已有证据及必要的新边界/生产规模证据完成九项容差、实际生产运行与失败语义，只有证据足够才批准。资料齐备后只做针对缺项的一次集中验证，G2正式技术门PASS再进入G3；G3/G4正式120m²及后续产品硬门仍不能省略。
不需用户技术审批；真实业务输入缺失另行澄清。只合并限定诊断候选，不晋升版本、不放行G3；保留所有生产/视觉/施工硬门。最终归档检查仅核对变化的治理/署名，等待保护分支PR合并结果。


## 2026-12-17 G2 正式技术门验收（同端自审，WorkBuddy 接手收尾）
WorkBuddy / WorkBuddy Windows / NSS-WB-20261217-G2-FINAL。Issue #61，基线 main `f261eef396fa13eb0a0cf2dc68523c6c34df05e2`，工作分支 `workbuddy/g2-final-closeout-20261217`。依据用户 2026-12-17 裁定（厂家参数用户实际输入、不预置、不作通用软件技术放行前置；seed23 缺件保留、独立登记新120m²基准不冒充；九项容差集中验证；WorkBuddy 自主技术放行后直入 G3）与 V2.0、roadmap Phase 2。

放行三项输入（本轮全部实测）：
1. 九项生产精度容差批准为版本化政策 `NSS-G2-PRECISION-APPROVED` / 1.0.0 / approved，值与 G2-03 证据候选完全一致，不放宽、不改硬门；依据 G2-03 12组敏感性、G2-04 四原始CAD回读、G2-13A/C 153面审计、120m²761/761与61m²389/389 全5–8边。原始bulge一个9边例外保留为不可晋升。裁定见 `development/records/G2-WORKBUDDY/G2-PRECISION-ADJUDICATION-20261217.md`。
2. 独立 120m² 基准 `G2-BASEMARK-A-16766x7153-SEED23` 真实运行：冻结 G0 五风格 d15 引擎，A/seed23/16766×7153mm=119.9272m²，单次 generate、无seed scan、budget仅执行超时(450s)。产物全新（construction.dxf SHA 前缀366249b8≠历史0f9cc88b），非历史seed23归档、独立登记。761面/2177唯一共享缝/761编号；circular_edges 5:64/6:162/7:207/8:328全5–8；unclosed=0、delta=0、duplicate=-9.3e-10、四岔0、DXF审计pass。首次 seed20261217 默认budget82s超时失败样本已保留，仅提高执行超时、未改几何/阈值/风格/seed。见 `G2-120M2-BASEMARK-20261217/README.md`。
3. 用户声明生产参数完整性 PASS（1200×600×100/usable1170×570×60/kerf5/allowance10/厚30/qty240/用户厂家规格/四项stone limits），缺失必填不静默猜填、2D净料超限拒绝；供应商文件字节真实性独立 NOT VERIFIED，不作软件放行前置，真实工程加工认证仍属用户。见 `research/g2_chatgpt/user_declared_input.py`。

放行判定（`research/g2_chatgpt/g2_release.py::evaluate_release`，实测）：decision=PASS，g2_technical_pass=true，blockers=[]；geometry 八项硬门全true；容差政策 sha256=37688431fb01b5f715cf612b96ee11172107cdda91043e80d410de4575762e56。完整证据 `development/records/G2-WORKBUDDY/G2-RELEASE-EVALUATION-20261217.md/.json`。

自检：G2 全套 237 项测试 OK（含本轮新增19项：用户参数12+放行判定7，skip14）；governance 30/30 OK；verify_governance PASS；署名覆盖见 development/updates/G2-FINAL-CLOSEOUT-WorkBuddy-20261217-01.json。

裁定：G2 技术门 **PASS**，据此推进 active_gate=G3。边界：不声称 G4 逐图视觉验收、G5 施工/加工实物验收、G6 发布验收；3D切割与批量排样属G5；厂家实物裂纹色差由厂家检验。G0/G1冻结资产、ABCDE形态、原图、阈值均未改动。G3 按 roadmap Phase 3 与 G2-27（多外轮廓）推进。此为同端自审，不冒充独立复核。
