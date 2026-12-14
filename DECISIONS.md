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

## 2026-12-14 OWNER OVERRIDE — DEVELOPMENT ENDPOINT RESPONSIBILITY

The owner explicitly changed the endpoint allocation after V2.0 was written:

- **Codex is the primary development endpoint and core technical lead**, including G0 source/baseline audit, G2 mathematical models/prototypes, G3 core generation engine, visual-critical calculations and later core integration.
- **WorkBuddy is Codex's supporting execution endpoint**, handling Codex-delegated, bounded, non-overlapping test/fixture, regression/performance, adapter, scaffolding, routine non-core, documentation, packaging and evidence tasks. WorkBuddy is not an independent G3 owner and cannot change the core algorithm/visual strategy/API without Codex acceptance.
- **ChatGPT owns G1 architecture and contracts** and prepares the application/domain/geometry/API/workflow/persistence/QA architecture for Codex review.
- Codex quota is scarce: reserve it for visual-critical computation, core implementation and decisive technical review. WorkBuddy/scripts handle repetitive and routine tasks. No paid upgrade/service without explicit owner approval.

This dated owner instruction supersedes the older endpoint-allocation wording in V2.0 §15.3 and any earlier DECISIONS.md phrasing **only as to which endpoint owns technical development and decisions**. It does not change V2.0 product requirements, geometry/fabrication hard gates, or the owner's final visual and practical-use acceptance authority. Codex reviews the G1 interface before treating it as frozen for G2/G3.

## 2026-12-14 OWNER OVERRIDE — CURRENT VISUAL ITERATION GRADE PRIORITY

The owner previously paused enforced large/medium/small area-ratio targeting for the current visual iteration, prioritizing the selected reference image's contour character, adjacency/interlock, seam direction and spatial rhythm.

- The product retains the V2.0 P/M/S area-target capability (35/50/15 target and accepted ranges) as an optional enforceable mode.
- **Current visual-first mode is `style_priority`:** P/M/S area ratios are reported but are not a hard pass/fail quota. The generator must not distort natural shapes, adjacency or reference-style rhythm merely to force those percentages.
- **`enforce_targets` mode** may apply the V2.0 area targets when explicitly selected/reactivated by the owner or user-facing product setting.
- The style learner must still extract and preserve size distribution, local scale rhythm and adjacency from the single selected reference image. Do not create artificial small-stone clusters or boundary concentration to meet a numeric ratio.
- This temporary iteration priority does not delete P/M/S functionality or amend the controlling V2.0 text. Any permanent product-default change requires a controlled specification revision.


## 2026-12-14 OWNER CLARIFICATION — WORKBUDDY APPLICATION-LAYER IMPLEMENTATION

The owner's original intent was Codex-led generation-algorithm development with WorkBuddy helping build the software application. The subsequent instruction that Codex is the primary developer and WorkBuddy supports Codex does not remove the application-layer role.

- Codex remains the overall primary technical lead and owns G0/G2/G3, the core generator, visual-critical geometry and core integration.
- WorkBuddy may own bounded application-layer modules on separate Issues/branches after G0/G1 release and G1 Engine Port freeze: desktop shell/UI, project workflow/persistence, CAD adapters/preview, reusable Style Library UI, material/stock forms, QA/edit/report/export presentation and packaging.
- WorkBuddy may build against the public Engine Port and mocks while runtime engine components are pending, but may not invent engine behavior or change the API/core geometry. Codex reviews cross-boundary compatibility and core-impacting integration.
- Full end-to-end application integration and release remain G6. This does not authorize source implementation while G0 is still open.

This clarification supplements the 2026-12-14 endpoint allocation and does not transfer core algorithm ownership away from Codex.
