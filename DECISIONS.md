# DECISIONS — Natural Stone Studio

This file is the concise index of owner-approved product decisions. The complete controlling text remains V2.0; this file does not replace it.

## Binding product decisions

1. **Master authority:** `docs/master-spec/NSS_Product_Requirements_Technical_Control_Master_V2.0.md` is the highest-priority product specification. Do not silently combine it with older V1.0/legacy requirements.
2. **Project identity:** Natural Stone Studio is a new independent product architecture. Historical projects/packages are evidence and reusable ideas only; old failed core generation flows are not automatically inherited.
3. **Explicitly cancelled:** seamless base-unit generation, base-unit tiling/repetition and base-unit export are cancelled by V2.0 §1.3. Do not reintroduce them without a new owner-approved specification revision.
4. **Main product:** arbitrary legal CAD boundary → selected user reference style → natural stone paving → fabrication checks → numbering/details/statistics/DXF.
5. **Reference policy:** only exact user-uploaded originals or images explicitly approved by the user. No AI-generated or network image may substitute for an original or acceptance reference.
6. **Single-style generation:** one generation run uses one main reference image by default. A/B/C/D/E remain independently profiled; no implicit blend.
7. **Visual goal:** 70–80%+ perceived shape/style similarity to the selected original; machine scores cannot claim human visual acceptance.
8. **Geometry hard gate:** every stone has at least five genuine effective edges; no fake vertices to inflate edge count. No triangles, regular quadrilaterals, sharp wedges, narrow fragments, four-way/cross junctions or long continuous seams.
9. **Joint default:** 0 mm. Non-zero joint only when the user sets it.
10. **P/M/S area target:** P/M/S = 35/50/15 by stone area; accepted ranges P 30–40%, M 45–55%, S 10–20%. M is the main body, P visual structure, S limited transition; S must not cluster.
11. **Size references:** P up to 1800 mm; M 400–1200 mm; S 200–600 mm. Overlap exists; no exclusive thresholds may be invented.
12. **Formal evaluation area:** 120 m²; smaller samples are for algorithm/geometry checks only.
13. **Fabrication:** stock/block constraints participate during generation. Verify individual 2D fit, thickness/3D cutting feasibility, and whole-batch nesting. No universal stock dimensions may be assumed.
14. **Editing and data consistency:** manual local edits must coordinate shared edges and update IDs, details, nesting and statistics; undo/recovery and project history required.
15. **Numbering/details:** P/M/S/W classes; unique identifiers; separate detail drawing IDs; identical geometry may share a detail only when fabrication conditions also match.
16. **DXF:** outline layer `0A-景观主线` ACI 4; seam layer `OF-填充` ACI 251; label layer `0F-铺装编号` ACI 7. Each shared seam is one unique independent PL entity; all stone regions must close for CAD hatch.
17. **Three quality gates:** design quality, fabrication quality, and construction/drawing delivery quality are independent; all must pass.
18. **Final release:** geometry, visual quality, fabrication, construction drawing and software stability must all pass. User retains final release approval.

## Evidence / status decisions

- **0.8.5-dev:** historical candidate; visual result explicitly NOT ACCEPTED.
- **0.8.6-dev:** current reported development checkpoint with source archive and wheel hashes recorded in `DEVELOPMENT-CHECKPOINT.md`; restored as immutable audit archives in recovery/0.8.6, not yet approved as authoritative baseline, and not a formal release.
- **A/B:** exact approved byte hashes are verified inside `NSS-development-checkpoint-0.6.15.zip`; standalone upload-location provenance still requires verification.
- **C/D/E:** exact original user-upload bytes, dimensions and SHA-256 are independently verified in `NSS_CDE_original_reference_assets.zip`; five binaries are now committed and clean-clone hashes passed (PR #11).
- **G0:** only currently open phase. No large-scale engine rewrite before evidence-backed G0 PASS; technical baseline selection is delegated to development/integration lead (owner instruction 2026-12-13).

## Open technical decisions — must not guess

- Exact canonical semantic-edge counting algorithm, angle tolerance and merge window.
- Mutually consistent P/M/S classification rules for overlapping size bands.
- Quantitative thresholds for acute angles, aspect ratio, neck width, curvature and seam continuity where V2.0 does not specify a number.
- Vendor-specific stock dimensions, kerf, allowances, cutting direction and process constraints.
- Formal test-set boundaries and deterministic seed policy beyond the 120 m² requirement.
- Exact preservation scope for A/B sealed behavior, to be derived from source fixtures and owner-confirmed results.

Record each decision with alternatives, evidence, owner approval and affected V2.0 sections. Do not silently rewrite this file; append a dated decision or update with traceable review.


## 2026-12-12 REPO-02 状态与待裁定补充

原始ABCDE已入main；文档分支名不得作为源码恢复证据。治理和精确原图迁移是用户明确授权的G0辅助工作，不属于产品源码基线晋升。

待G1裁定：围边W独立级别与P/M/S面积统计的归属、大小写w历史兼容、默认编号位数及超限扩展。不得把围边从总面积分母移除来凑比例，不得在未裁定前伪称编号实现已验收。


## 2026-12-12 REPO-04 恢复与入口裁定

精确0.8.6包已从根目录恢复并独立核验，旧“不可得”结论仅代表旧盘点范围。允许按用户仓库接续要求保存小体量原包供只读G0审计；不推广为活动源码基线、不认可原算法或视觉。固定提示词仅指向START-HERE，具体任务由仓库动态维护。


## 2026-12-12 当前A图已由用户明确替换

A-r2-20261212：references/originals/A/REF-A-original.webp，SHA256 be5fdd0e020b0efdae0ac217a2d3fe7cf11ced568c83d04f2cf8da9cd729cc52，60580字节，1875×839；来源为用户本轮image(10).webp。旧A e3b1ce08d19577bde1c3191cf3148ec1bba0d825c20dbdd7fefa667c17736f32仅供历史，不能继续作为当前对照图。新A的学习/profile/缓存/路由及视觉指标必须重新核验，历史候选报告不代表新A效果。B–E、产品总纲和不可变源码恢复包不变。完整来源与影响见references/A/REFERENCE-CHANGE-20261212.md，Issue #19。


## 2026-12-12 当前B图已由用户明确替换

B-r2-20261212：references/originals/B/REF-B-original.webp，SHA256 b0d1d9787763bc02966dd958c4c178f46a91b864f63fcd876a5af6bdaad20416，31690字节，1254×1254；来源用户本轮image(20261212-154800).webp。旧B 5a900728e55d981626422f03b34c6a27037db29f9d5cad369227a4ca6ef45113仅供历史追溯；新B学习/profile/缓存/路由及视觉指标须重新核验。当前A-r2、C–E、总纲和历史恢复原包不变。完整来源与影响见references/B/REFERENCE-CHANGE-20261212.md（Issue #21）。


## 2026-12-12 REPO-05 用户新增成果交付要求

全部开发成果必须在本GitHub仓库（Git/同仓库Releases/已批准LFS）可获取；本地仅临时工作区，无关聊天不需同步，有效需求与决定必须整理入库。该要求取代旧规则允许仅靠外部私有归档交接的口径。更新须署名，未完成成果也推送可恢复检查点；远端获取未验证不声称交付完整。不变更产品总纲、原图身份或阶段放行。Issue #23。


## 2026-12-13 REPO-06 用户成本与技术自治授权

用户只负责视觉和施工功能验收，其余技术判断交给开发端。开发/集成端承担技术负责人角色，自行做算法、架构、技术基线、修复、测试和内部阶段放行，不再等待用户或固定旧会话审批；真实质量证据不能省略。成本规则见governance/COST-AND-AUTONOMY.md：默认节约、定点读取、工具代算、完整功能块、有限实验、相关检查，不擅自高成本模型/多代理/付费资源。新增支出需具体额度授权；无法读平台账单如实标未提供。本条覆盖旧用户技术审批口径，不改变总纲正文或原始ABCDE，不把任何现有Gate改为PASS。Issue #26。


## 2026-12-18 UI-03 导出不再因质量不合格被锁死

用户裁定（Issue #91）：生成铺装不满足要求时，**导出 DXF 的按钮不得锁死**，软件只保留提醒，由用户自行决定是否导出。

技术口径由开发端判定并记录：分缝偏差（`shared_seam_unresolved`，共享缝无法在满足风格规则的前提下保持唯一缝形）与回读发现的不合格内部共享缝属于**不完美**，降级为警告并写入导出报告，导出前由用户确认；区域数量不符、编号/几何数量不符、外轮廓或分缝回读不符、重线断线未闭合、填充区域与原边界不符、编号与实际围合不匹配、空方案属于**错误**，仍然拒绝导出且不覆盖已有文件。

理由：偏差图纸仍可读、可核对，最终判断权在使用者；错误图纸若放行会把问题推到施工环节。**未放宽任何几何阈值，未改生成门，未改 `production_released=false`，施工放行结论不变。** 该裁定只改二维试用版的导出行为，不涉及加工编号层、大样与统计（G5）。


## 2026-12-18 UI-04 导出改用引擎区域模型，曲线按容差提醒

用户裁定（Issue #97）：带圆弧、凸度多段线、圆、样条或孔洞的工程图必须能导出，边界按原图几何原样输出。

技术口径由开发端判定并记录：导出的边界不再是「原图全部实体」，而是**生成时实际使用的那批源实体**（按 handle 取自引擎的区域划分），因此圆弧仍是圆弧、凸度仍是凸度、圆仍是圆，同时与铺装生成使用的边界完全同源；不属于任何区域的实体不参与导出。审计使用引擎报告的精细边界路径（0.01 mm 展平、0.05 mm 拼接容差）而不是导出文件的展平结果。

直边图纸的判定不变，仍是严格拒绝导出。曲线图纸按曲线容差判定：铺装与边界面积差容差为每 mm 边界 0.02 mm²，石材重叠与编号归属仍为硬门；丁字接点造成的未闭合间隙与分缝闭合区域数差异作为**提醒**写入导出报告，不阻断导出。理由：丁字接点是冻结引擎缝网的既有拓扑特征（节点度数不为偶数），不是导出缺陷，也不该让使用者拿不到图纸；真正的结构性错误（区域数量、编号数量、实体数量、回读几何、石材重叠、编号与围合不匹配）仍然拒绝导出。**未改冻结引擎、未改生成门、未放宽任何几何阈值，施工放行结论不变。**


## 2026-12-19 G3 分区自交的判定与种子恢复（PERF-01-G3）

技术口径由开发端判定并记录（Issue #95 / PR #96 接续）。

**分区自交 = 节点图非平面，不是缝形问题。** 判定依据是**直线节点图交叉**：
把每条边的两端连成直线段后两两求交，交点处两块石互相穿过 →
拥有这两条缝的那块石头没有闭合面 → `field_limits.stone` 抛
`Open or intersecting stone` → 整版 `check` 失败。南京原图 25 区里
**6 个区的失败签名完全一致**（8/11/12/13/15/24 区，各 2 处交叉）。

**交点搜索够不着这类交叉，两个杠杆都试过了**：
1. 沿源曲线滑动边界接点 —— 只能动「源曲线边的端点」，而每个区至少有一对
   交叉缝的四个端点**全是内部节点**，滑动碰不到；
2. 用冻结接缝变体库重选缝形 —— 对 6 个区 × 每对交叉缝 × 5×5 变体组合
   **穷举验证，干净组合 0/25**，因为交叉由节点位置决定，缝形改不动。

因此新增 `research/g2_chatgpt/partition_guard.py`：
- 先按冻结变体库尝试重选修复（要求：交叉消失、不产生新交叉、涉及石材全部过整门）；
- 仍不可修且**没有可滑动接点**时，判为「分区坏了」并**快速失败**
  （约 13 s），不再把 900 s 预算烧在一个永远过不了的布局上；
- 判据用的「可滑动接点」规则与冻结 `plan_slides` 完全一致（源曲线边、
  弧长 > 140 mm 合并窗口、且被另一条边共享）。

**种子恢复采用冻结 G0 自己的机制**，不是新发明：请求种子不过硬门时，
依次试 `seed, seed±1, seed±2`，**每次都是同一引擎、同一区域、同一阈值**，
不放宽任何门槛，不改风格剖面，不改源实体。记录 `requested_seed` /
`effective_seed` / `seed_attempts`。首次即通过的区域**输出逐字节不变**
（南京 1 区 `layout.json` SHA-256 与交接登记值 `d6a4422e…b2f94` 相同）。
请求种子用满 900 s 预算，恢复种子用 300 s（`RECOVERY_BUDGET_SECONDS`）。

**未改冻结文件、未改任何几何阈值、未改生成门、未改 `production_released=false`。**
施工放行结论不变。
