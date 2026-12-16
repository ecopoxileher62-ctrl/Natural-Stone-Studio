# G2-06 集成回归与技术放行报告

日期：2026-12-16  
执行端：ChatGPT / Chat  
会话：ChatGPT-Chat-G2-20261216-02  
分支：`chatgpt/g2-core-20261216`  
基线：`260e1203e338d7c08b46dbf0266ff9d30426854b`  
状态：**G2-06 DONE / PASS（CI Run #49719472091，76/76 G2测试通过，其中27项G2-06新增测试）；G2整体仍 NOT VERIFIED，G3不放行。**

## 1. 目标

对 G2-01～05 已完成的诊断适配、拓扑转换、来源映射、候选精度政策及原料请求绑定进行一次统一回归，确认：
- G0 已验收归档数据在 G2 接入中不发生几何/拓扑改变；
- 原始 CAD provenance 缺失时不会被合成来源伪装；
- G1 共享缝、边界段、面及节点语义保持一致；
- 四类固定原生 CAD 的来源参数映射仍完整；
- 候选精度值仍未被误升级为生产值；
- 原料规格、请求摘要、spec revision 与加工 gate 一致绑定；
- 未知供应商、诊断输入和未完成结果不会被错误提升为生产 PASS。

## 2. 实现

新增：`research/g2_chatgpt/test_g2_integrated_regression.py`

10 项集成测试：
1. 冻结 G0 120m² A seed23 拓扑数量、唯一共享缝、零四岔、覆盖、重叠、边界漂移和面积守恒。
2. 120m² 归档几何缺少原始 CAD provenance 时必须拒绝构造生产来源边界。
3. 使用明确标记的 synthetic rectangle diagnostic fixture 转换为 G1 诊断结果，核对 761 faces、2177 seams、107 boundary segments、1524 nodes 和双侧共享缝引用；设计/加工/交付 QA 均保持 NOT VERIFIED。
4. 四份原生 CAD DXF 的 SHA-256、source interval 完整覆盖及独立弦差。
5. 12 组有效边敏感性结果、5–8 硬门及 candidate_not_approved 状态。
6. 原料/石材限制存在但供应商证明缺失时保持 NOT VERIFIED。
7. RFC 8785 请求/结果摘要、注册请求摘要、防篡改及非 completed 终态。
8. generation 请求摘要绑定 stock_specs、stone_limits 与 fabrication spec revision；篡改原料尺寸必须拒绝。
9. validate_fabrication 的 spec revision、供应商子门及 overall PASS 防误晋升。
10. diagnostic-only generation 不得把 fabrication QA 声称为 PASS。

## 3. 严格保护范围

- 不调用 G0 generator，不创建新铺装，不重生成或比较 ABCDE。
- 不修改 G0/G1 冻结源码、原始意向图、归档几何、DXF、报告、G1 schema 或生产容差。
- 不进行 seed/参数扫描；只使用固定归档样本和已有原生 CAD。
- 合成边界、供应商凭证及示例请求仅为诊断/单测夹具，不代表原始用户 CAD 或真实供应商。
- 不把本回归描述为生产 runtime、真实厂家切割、3D cut 或批量 nesting 已通过。

## 4. 实际验证结果

GitHub Actions **Run #49718517010** 在 commit `ce3bb3a5a2c175c6ef7dc2b59ce41689da87f6f5` 上完成，结论 SUCCESS：
- G2 全套回归：**59/59 PASS**，运行 22.930 秒；其中本报告新增 G2-06 集成测试 **10/10 PASS**。
- G1 schema validator：PASS。
- Governance integrity：PASS（五份冻结原件、Master V2.0、入口链接、控制文件和状态一致性）。
- Recovery integrity：PASS（恢复包 CRC PASS、源码清单 223 项匹配、wheel 包文件 64 项匹配）。
- Governance unit tests：**30/30 PASS**，运行 1.509 秒。
- Named attribution：**18 份署名日志覆盖 47 个变更路径，PASS**。
- 依赖环境：GitHub Actions Ubuntu / Python 3.12.16；jsonschema 4.24.0、rfc8785 0.1.4、Shapely 2.1.2、NumPy 2.2.6、SciPy 1.15.3、Pillow 13.0.0、ezdxf 1.4.5。

本次首批 10 项集成测试全部通过，没有失败实体/坐标需要归档，也没有触发修复重试。以上结果只证明固定归档输入与诊断适配合同的回归一致性。注意：该首批回归未覆盖完整异步任务生命周期，因此不单独关闭 G2-06。

## 5. G2-06 结论与后续边界

首批 10 项集成回归及异步任务生命周期扩展均已通过真实 GitHub Actions。G2-06 完整覆盖 Issue #61 的回归与消息生命周期检查，**DONE / PASS**。新增实现：
- `research/g2_chatgpt/job_lifecycle.py`：JCS请求登记、accepted/job_id绑定、事件关联、重复started拒绝、exactly-one terminal、终态后拒绝事件、异步终态job_id要求、cancel独立request_id/target job绑定及cancel ack不替代原任务终态。
- `research/g2_chatgpt/test_g2_job_lifecycle.py`：16项固定消息生命周期正反例，等待第二轮CI。

**G2 总体仍 NOT VERIFIED，G3 继续 BLOCKED**，生产级证据尚未成立：
1. G2-03 九项精度字段目前仍是 candidate_not_approved；不能将候选值当成生产容差启用。
2. 120m² G0 归档几何本身缺少原始 source_entities/source_spans；synthetic rectangle 仅用于 G1 诊断转换，不能冒充原始 CAD provenance。
3. 尚无真实供应商规格文件/证明及经核实的可用荒料尺寸、工艺、库存等生产数据。
4. 当前证据没有真实产品 runtime 对任意客户 CAD 执行完整 G0→G1 生产请求，也没有实际厂家 3D 切割/批量 nesting 执行结果。

因此本次只关闭 G2-06 回归测试工作包，不宣布 G2 全阶段技术放行，不解除 G3 阻断。上述生产缺口需在后续 G2 范围内由开发端明确闭合条件和实现路径；不得以更多合成 fixture 或重复跑同一测试代替。


## 6. 异步任务生命周期补充（G2-06 第二批，CI 待执行）

Issue #61 的 G2 Engine Port 范围明确包含异步任务终态与错误语义。首批 10 项几何/来源/精度/加工集成回归通过后，重新逐项核对 G1 Engine API，发现原 G1 schema validator 只验证 accepted/event/terminal 的单条消息关联，未维护完整状态序列，尚不足以证明以下运行时接收语义：
- 一个请求只能接受一次 job acknowledgement，accepted job_id 必须绑定原 request_id / operation / JCS digest；
- event 必须属于已接受的 job；重复 started、job_id 错配均拒绝；
- 一个异步任务只能有一个 completed / failed / cancelled terminal；终态之后的 event/terminal 必须拒绝；
- 异步 terminal 必须携带已登记 job_id；
- cancel 使用独立 request_id 和 request digest，目标 job_id 必须是原任务；cancel acknowledgement 不得替代原任务 terminal，原任务仍须产生自己的 cancelled/failed/completed 终态。

为此新增：
- `research/g2_chatgpt/job_lifecycle.py`
- `research/g2_chatgpt/test_g2_job_lifecycle.py`（16 项测试）

该状态机是 G1 transport contract 的接收侧诊断保护，不声称已经部署生产 worker、消息队列、真实安全取消检查点或 G0 生产 runtime。第二批 CI 完成前，G2-06 不关闭。


## 7. G2-06 最终结论（Run #49719472091）

- Commit：`408ed0107250ebbc24d82bf373c4245a6d27602b`
- G2 全套回归：**76/76 PASS**，22.360 秒。
- G2-06 新增测试：首批几何/来源/精度/加工集成 10 项 + 异步生命周期 17 项 = **27/27 PASS**。
- G1 schema：PASS；治理完整性：PASS；恢复完整性：PASS。
- 治理单测：30/30 PASS，1.588 秒。
- 署名覆盖：21 份新增署名日志覆盖 52 个变更路径，PASS。
- 无失败测试，无修复重试。固定负例中 failed_item 的 entity_ids 与 failed_coordinates_mm 均按原值保留。
- 依赖仍使用 workflow 锁定版本；未新增依赖、未调用生成器、未重跑 ABCDE。

**G2-06 技术回归/消息生命周期工作包 DONE / PASS。G2 总体仍 NOT VERIFIED，G3 继续 BLOCKED**：生产容差未批准、120m²原始 CAD provenance 缺失、真实供应商规格/证明缺失、生产 G0→G1 worker/runtime 未实际部署/执行。该边界不得被本次 fixture/CI PASS 覆盖。


## 8. G2 native CAD source re-evaluation inside the worker (2026-12-16)

The local G1 `validate_boundary` worker previously checked the client-supplied source mapping structure, while independent native CAD re-evaluation happened in the request-building test helper. That split did not fully exercise the G1 runtime requirement that the CAD adapter reopen the immutable source and independently verify its mapping.

The worker now performs the source verification itself for complete mappings:
- Resolve `source_asset_sha256` against the immutable `G0-LIVE-REGION/curve-members.json` catalogue only.
- Reopen the exact original DXF bytes from the archived ZIP through the existing native audit path; verify the registered SHA and G0 geometry SHA.
- Independently re-evaluate original native entities and source parameter intervals; regenerate chord-error measurements and G1 per-chord mappings.
- Rebuild and JCS-compare source SHA, units, affine transform, entity catalogue, span catalogue and every normalized ring/source mapping against the submitted request.
- Unknown source hashes and any mismatch are rejected with a correlated failed terminal. Incomplete mappings remain `needs_review`; they are not promoted.

New adversarial tests modify a chord-error value or affine transform and then correctly recompute the outer RFC 8785 request digest. The worker must still reject each because the payload no longer matches the immutable native CAD source.

**Scope boundary:** resolver support is limited to four archived diagnostic CAD fixtures (ARC/SPLINE/bulge/hole). This is not yet a general managed project asset resolver, arbitrary customer CAD support, production G0 generation, approved precision policy, supplier verification or fabrication runtime. CI for this extension is pending.
