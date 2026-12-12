# Natural Stone Studio｜V2.0 开发路线图、需求追踪与强制验收关卡

版本：PLAN-V2.0.1  
日期：2026-12-12  
产品最高依据：`docs/master-spec/NSS_Product_Requirements_Technical_Control_Master_V2.0.md`  
关键决策索引：`DECISIONS.md`  
视觉资产身份登记：`references/ABCDE-ORIGINAL-IMAGE-REGISTER.md`

> 本文件定义实施顺序和放行机制，不替代产品总纲。与 V2.0 冲突时以 V2.0 为准；任何未定义阈值不得由开发端猜测，必须登记为待裁定项。

## 1. 目标与执行原则

交付完整可用的天然毛石碎拼设计软件：输入合法 CAD 区域、用户选择的一张意向图、厂家荒料和加工条件，生成自然且符合几何与加工要求的铺装，完成质量检查、人工调整、编号、大样、工程统计和施工图/DXF输出。

开发顺序遵循 V2.0 第十五、十六章：历史/基线核验 → 总体架构 → 算法研究与技术决策 → 最小可行性验证 → 核心引擎 → 完整软件。不得跳过数学与几何可行性验证直接大规模编码。

## 2. 角色与权限

- **产品所有者（用户）**：批准产品范围、视觉目标、重大变更、正式视觉结果和最终发布。
- **总技术负责人/总工（ChatGPT）**：技术路线裁定、核心架构/算法审查、整体验收、阶段放行和风险裁定。
- **执行端（Codex / ChatGPT 对话 / Work）**：在已放行阶段内实施、测试、记录、提交 PR；可轮流工作，不得各自建立独立事实源。
- **集成负责人**：维护 GitHub Issue、分支、PR、冲突、版本指针和交接记录。

日常低风险编码和修复可在当前已批准阶段自主执行。核心路线、数据结构、硬门、风格参考、加工模型和验收标准变更必须事先报批。

## 3. G0–G6 强制 HOLD 关卡

每关按“执行 → 自测 → 冻结候选 → 提交证据 → 总工整体验收 → 明确放行/退回”运行。开发端自测、Work/Codex 互相认可、CI 通过均不能替代总工验收；G4 视觉关还必须取得用户认可。

状态只允许：
- **PASS**：证据完整，全部硬门通过，书面放行下一阶段。
- **FAIL**：存在已确认不合格项，退回当前阶段。
- **NOT VERIFIED**：证据缺失、不可复现或无法直接检查；不得当作通过。

| 关卡 | 阶段 | 强制暂停点 | 总工/用户验收范围 |
|---|---|---|---|
| G0 | 历史资产与唯一基线 | 源码迁移/核心开发前 | 0.8.6-dev真实源码、历史谱系、A/B封版保护、CDE原图、依赖与回滚 |
| G1 | 产品技术架构 | 大规模算法研究/实现前 | 数据模型、模块边界、接口、几何不变量、CAD与加工数据流 |
| G2 | 算法研究与最小可行性验证 | 主引擎大规模实现前 | 数学模型、候选路线对比、最小原型、失败证据、复杂度与可行性 |
| G3 | 通用核心生成引擎 | 进入正式风格视觉评测前 | 任意边界生成、拓扑/几何硬门、共享缝唯一、120㎡几何与回归 |
| G4 | ABCDE独立风格与视觉验收 | 进入加工/施工图最终集成前 | 五张原图逐张身份核验、风格隔离、120㎡样板、跨边界泛化；用户最终视觉批准 |
| G5 | 加工、人工编辑、编号和施工图 | 发布候选前 | 荒料三维/批量排样、质量门、人工调整、编号、大样、DXF、统计、CAD实测 |
| G6 | 完整软件集成与正式发布 | 正式发布前 | UI工作流、项目持久化、稳定性、安装、性能、回归、跨端同步；总工PASS+用户发布批准 |

**不得越关开发或合并后续阶段的核心实现。** 当前唯一开放阶段为 G0。可并行进行不修改源码的资料盘点，但同一 Issue/文件同一时刻只允许一个写入负责人。

## 4. 分阶段工作范围与交付

### Phase 0 — 历史资产恢复与基线锁定（G0）

1. 完成 Library 全分页资产盘点；记录路径、文件名、大小、版本、SHA-256、来源。
2. 核验 0.8.6-dev 源码 ZIP：SHA-256 `c1eceddf83c66579d54ba569480834c3542652e19a7ae68ea16c31da8ff677c6`；核验其 223/223 manifest 与 ZIP CRC。
3. 核验 wheel `natural_stone_studio-0.8.6.dev0-py3-none-any.whl`：SHA-256 `6b6748fbd28edf5f9fb272350eb8c68c0ae324ce7b8fbba00761105a193bb762`；核验 64/64 文件与源码树字节一致。
4. 复核 0.8.5-dev、0.8.6-dev、0.6.15/0.6.16、M9-07 Stage 3/4、WIP、patch 和 279MB Codex Handoff 的祖先关系、内容差异和证据，不按版本号选基线。
5. 对照 Issue #1 的 P0 A/B 路由/审批/排序问题，逐项核验 0.8.6-dev 是否确实修复；checkpoint 声明不等于代码实证。
6. 建立 A/B 封版行为回归清单，保护历史视觉排序适配器、生成路径和共享几何成果；旧版代码仅作为证据/候选，不自动继承。
7. 恢复 A/B/C/D/E 五张用户原始图的原始字节；核验来源、尺寸、字节数、SHA-256。禁止生成图、网络图、重绘图、压缩副本替代。
8. 明确仓库现状：目前 main 只有治理/审计文档，没有完整应用源码；不能宣称 GitHub 已可构建。
9. 提交唯一基线建议、差异报告、完整哈希清单、回滚方案及原图资产包。

G0交付：完整资产索引、源码谱系、0.8.6逐项核验、A/B保护测试清单、ABCDE原图清单/包、唯一基线建议。总工审查后再由用户批准基线。

### Phase 1 — 产品与技术总体架构（G1）

- 逐条将 V2.0 六模块 M1–M6 映射到软件模块、数据模型、API、UI和持久化对象。
- 统一单位/坐标系/几何精度/容差策略。
- 定义区域、外环、孔洞、石材面、节点、唯一共享边、风格档案、荒料规格、加工排样、大样和编号的数据结构。
- 设计 CAD 导入/预处理/原始边界保留/多区域管理及 DWG 转换适配。
- 设计意向图库与单任务单风格绑定机制。
- 设计生成、人工调整、局部重排、撤销恢复、项目保存和数据一致性架构。
- 共享接缝是唯一对象；相邻面必须引用同一共享几何。
- 明确质量门与模块边界；不能让拓扑生成、形态生成、加工验证、DXF 导出相互越权。
- 输出架构图、模块依赖、数据字典、接口契约、异常/恢复流程和技术决策记录。

G1必须先完成架构评审；不要求开发端此时写完整引擎。

### Phase 2 — 数学模型、算法路线与最小可行性验证（G2）

- 对全域连续剖分、天然石材形态合成、凸凹互补、共享缝协调、边界收口、P/M/S生成期控制分别建立可验证模型。
- 比较候选路线的几何保证、视觉表达能力、边界适应性、加工约束兼容性、计算成本、失败模式和可维护性。
- 不得把 Voronoi/三角网格/其他骨架分区直接当作最终石材轮廓；如作为辅助拓扑工具，必须证明最终形态不会呈现机械蜂窝或网格。
- 先做最小原型和反例测试，明确哪些不变量可数学保证、哪些只能统计/经验控制。
- 加工模型必须覆盖单块二维轮廓可排入、厚度方向可切出、整批多荒料排样三层约束。
- 失败时提交根因、失败坐标、可复现实验、替代路线和成本比较；禁止无限重复已失败路线。
- 形成算法决策记录及原型证据；总工 G2 PASS 后才允许大规模主引擎实现。

### Phase 3 — 通用核心生成引擎与几何质量（G3）

- 任意合法 CAD 边界：闭合外环、孔洞、多区域、凹形、L/U形、狭长和复杂曲线。
- 边界预处理须检查闭合、自交、重复/重叠线、微小误差、内外环、单位与坐标；原始 CAD 边界不可被静默覆盖。
- 内部布局与边界围合协同生成；不得先生成内部再用碎片填边。
- 每块至少5条真实有效边，主要5–7边、允许8边；禁止伪造折点凑边数。
- 禁止三角板、规则四边板、尖楔、狭长碎片、哑铃形、严重凹陷/窄颈、四岔/十字缝、长贯通缝和机械网格。
- 曲边+自然折曲+局部直段混合，凸凹互补，避免卵石化、气泡化、过度圆润、统一圆弧、机械Voronoi和随机锯齿。
- 默认接缝0mm；用户主动指定后才启用非零缝。
- P/M/S面积目标35/50/15，允许30–40/45–55/10–20，按面积统计并在生成期参与；尺寸参考大≤1800mm、中400–1200mm、小200–600mm。重叠区分类不得擅自设互斥阈值。
- 质量报告包括覆盖、重叠、空洞、面积守恒、边数、节点、共享边、边界、级配、尺寸和失败坐标。
- 120㎡作为正式几何样板；矩形、曲线、L/U、狭长、多凹角、树池孔洞、多区域均纳入回归，多随机种子验证稳定性。
- 小样只作算法验证，不可代替120㎡正式验收。

### Phase 4 — ABCDE独立风格学习与视觉验收（G4）

- 支持用户自行管理/持续添加意向图库；每个生成任务只选择一张主要意向图，除非用户明确批准混合风格。
- A/B/C/D/E分别建立学习档案，禁止混合训练或跨风格隐式调用。
- 原图保持字节不变；对比图只允许展示原图等比例缩放和软件真实输出，不裁切、不重绘、不补画、不用生成/网络图替代。
- 分析轮廓、大小、姿态、方向、曲直线比例、邻接关系、密度、形态节奏和边界风格。
- 生成过程记录原图SHA-256、风格档案版本、引擎版本、CAD边界、参数、随机种子。
- 五种风格分别在120㎡正式样板及多个不同CAD边界上验证；输出全图和局部细节。
- 目标70%–80%形态相似度由用户视觉评审确认；机器指标不能冒充人眼相似度。
- G4须逐风格记录 PASS/FAIL/NOT VERIFIED；不得用A/B结果推定C/D/E通过。

### Phase 5 — 加工、质量门、人工编辑与施工图（G5）

- 荒料规格库：长宽高、成品厚度、锯缝、损耗、加工余量、有效尺寸、加工方向/方式、厂家及规格编号。
- 加工约束参与生成，不得生成后单纯删除超限板。
- 单块校验：面积、长宽、最小有效宽度、局部颈宽、二维轮廓排样、厚度方向可切割性、切割损耗。
- 整批排样：旋转/镜像/方向、锯缝、安全余量、多规格荒料组合、荒料数量、利用率、边角料、来源位置及异常编号。
- 三道独立质量门：设计、加工、施工交付。
- 人工调整：选板、改大小/轮廓/接缝/邻接、局部替换/重排/边界收口；共享边联动、撤销恢复；修改后重跑受影响质量门。
- 自动编号 P/M/S/W，编号唯一且总图/大样/统计一致；局部更新尽量保留未受影响编号。
- 大样独立编号；详细标注最大长宽、关键边长/转折/角度、最小有效宽度、厚度、面积及曲线信息；相同几何且加工条件一致时可合并大样。
- DXF图层/颜色：`0A-景观主线` ACI 4；`OF-填充` ACI 251；`0F-铺装编号` ACI 7。
- 每根相邻分缝为独立 PL；共享缝只输出一个唯一对象；闭合区域可填充；无重复/重叠/断线。
- 输出总图、编号索引、大样图集、荒料下料、加工异常、工程统计；CSV/Excel等格式。
- 真实CAD打开验证图层、颜色、闭合填充、标注、编号、统计和抽样下料。

### Phase 6 — 完整软件、稳定性与正式发布（G6）

- 完整用户流程：新建项目、CAD导入、选择/上传意向图、荒料和加工条件、生成、预览、质量检查、人工调整、编号/大样/统计、导出。
- 基础/专业/高级参数分级；普通设计师只需操作必要参数。
- 项目数据保存/另存为/自动保存/撤销/恢复/版本回退；几何、编号、大样、排样、统计一致。
- 异常提示、长任务进度、日志、崩溃恢复。
- Windows 实机和干净环境安装/升级/卸载测试；运行环境、依赖和打包可复现。
- 全量回归、性能/内存、大边界、多区域、异常输入、长期运行测试。
- 跨端同步测试：两份独立克隆按 Issue/分支/PR/合并/拉取完整走通；验证冲突处理与状态刷新。
- 发布包绑定 commit、版本、依赖锁、测试报告、SHA-256、回滚说明、用户手册和已知限制。
- 总工 G6 PASS 后仍需用户明确批准正式发布。

## 5. V2.0需求追踪矩阵

| V2.0章节 | 必须覆盖内容 | 对应阶段/关卡 |
|---|---|---|
| 1–2 | 产品定位、六模块、取消基础单元功能 | G0–G1 |
| 3 | DXF/DWG输入、边界预处理、孔洞、多区域、原始边界保护 | G1、G3、G6 |
| 4 | 意向图库、特征学习、单图原则、70–80%目标 | G1、G2、G4 |
| 5 | 荒料库、生成期约束、单块三维加工、批量排样、失败处理 | G1、G2、G5 |
| 6 | 自然形态、≥5有效边、接缝0、P/M/S、尺寸和边界适应 | G2、G3、G4 |
| 7 | 三道质量门、人工调整、共享边联动 | G1、G3、G5 |
| 8 | P/M/S/W编号、唯一性、局部稳定 | G5 |
| 9 | 独立大样、详细尺寸、同轮廓合并 | G5 |
| 10 | DXF层色、独立PL、共享缝唯一、闭合填充、排版 | G5 |
| 11 | 工程/荒料统计及CSV/Excel导出 | G5 |
| 12 | 项目文件、版本、撤销恢复、数据一致性 | G1、G6 |
| 13 | 用户流程、参数分级和默认值 | G1、G6 |
| 14 | 几何/视觉/加工/施工验收和8类场景 | G2–G5 |
| 15 | 独立架构、技术决策、复核和成本控制 | 全阶段 |
| 16–17 | P0–P5实施顺序及最终交付定义 | G0–G6 |

## 6. 必须保留的待裁定项（不许开发端自行猜测）

1. **有效边计数算法**：V2.0规定真实有效边≥5，但没有在正文锁定角度阈值、合并窗口和曲线折算方法。历史0.15°/140mm口径只能作为候选，须G1基于意向图和几何定义审查后确定。
2. **P/M/S重叠尺寸区间**：大/中/小尺寸参考存在重叠，V2.0明确要求结合产品尺寸参数和面积级配分类；不得擅自硬切互斥阈值。
3. **尖角、长宽比、窄颈、曲率等阈值**：未在V2.0完全量化的，需形成候选、依据和用户/总工确认，不得伪造既定标准。
4. **荒料工艺参数**：没有通用固定值；须用户选择厂家规格或输入，不得虚构默认荒料。
5. **视觉相似度**：70–80%是用户感知目标，不得把某个机器分数直接换算成通过。
6. **A/B封版保护范围**：以可复现历史代码/测试/用户确认成果确定，不能只按报告文字或文件名判断。
7. **原图身份**：只有原始字节、来源和哈希相互匹配后才算核验通过。

任何新发现的冲突必须写入 `DECISIONS.md` 或单独决策记录，并在解决前阻止受影响模块进入实现。

## 7. 三端同步与变更控制

- GitHub 是活动源码、Issue、PR、任务状态和已批准决策的唯一事实源；聊天、Work、Codex 不能各自保存独立“最新版本”。
- 每个端点开始前读取最新 main SHA、V2.0、AGENTS、DECISIONS、CHECKPOINT、TASK-BOARD、SYNC-PROTOCOL、当前 Issue/PR。
- 每个 Issue 仅一个写入负责人；其他端点只读或领取不同文件范围的任务。
- 所有代码改动在独立分支；PR必须附基线SHA、变更路径、测试原始证据、失败样本和回滚方式。
- 不直接推 main、不强推、不覆盖其他端点提交。合并后所有端点重新拉取 main 并记录新 SHA。
- GitHub Watch/通知只作提醒，不代表实时同步；每次开始和提交前都要主动拉取核验。
- 资料空间是历史/大文件/对话归档，不是Git仓库，不具备原生提交、分支、互斥锁或实时同步能力。
- 在 G0 期间允许并行只读审计；源码写入权必须明确指定唯一负责人。
- 未完成双克隆 smoke test、分支保护和基础 CI 之前，不得宣称三端“无缝自动同步”。

## 8. 共用阶段交付模板

每个阶段的 Issue/PR 必须提供：
1. 任务编号、负责人、分支、起始/候选 commit SHA。
2. 对应 V2.0章节和需求追踪矩阵条目。
3. 改动文件与接口/数据结构差异。
4. 实际运行命令、环境、依赖版本和完整日志。
5. 原始 JSON/CSV/测试数据/失败坐标/输出文件哈希。
6. 成功与失败样本，不得只展示最佳结果。
7. 与上一可信基线的回归比较。
8. 未解决问题、风险、技术债和回滚方案。
9. 申请的关卡编号。
10. 执行端自评 PASS/FAIL/NOT VERIFIED。

## 9. 当前状态与最近行动

- 当前 PR #4 为治理文件 PR；只有在审阅并合并后，相关文件才进入 main。
- main 当前仅含 README、DEVELOPMENT-CHECKPOINT 和 GENERATOR-REGRESSION-AUDIT 等少量治理/审计文件；完整应用源码、测试树、构建工作流尚未进入仓库。
- main 的 checkpoint 报告 0.8.6-dev 源码包和 wheel 的哈希/manifest结果，但这不等于代码已经导入 GitHub，也不等于视觉验收通过。
- 0.8.5的视觉候选被明确拒绝；0.8.6-dev为当前待核验候选，尚未获G0基线批准，也非正式版本。
- A/B精确字节已从0.6.15检查点提取并匹配批准哈希，独立上传路径仍待核验；C/D/E原图已从资料空间CDE包恢复并独立核验。五张原图的GitHub二进制迁移仍待完成。C/D/E原始字节已在资料空间包中恢复并核验，但五张原图均尚未提交GitHub。
- Issue #1是A/B生成路线P0审计；Issue #6是G0基线恢复。两者必须合并成一条证据链，不可并行重复修同一问题。
- 近期唯一开放阶段：G0。允许其他开发端开始只读资料/源码审计，但必须先恢复0.8.6-dev真实源码包；不得进行源码写入或大规模生成器重构。G0完成后停止，提交总工与用户审查。

## 10. 总工验收日志

每次关卡审查在 `governance/ACCEPTANCE-LOG.md` 追加不可覆盖记录：Gate、日期、候选SHA、审查V2.0章节、证据/复现命令、硬门结果、失败/未验证项、PASS/FAIL/NOT VERIFIED、是否放行、用户确认项。更正只能追加并引用旧记录。


## 9. Baseline semantics and explicit V2.0 supersession

- G0 selects a **recoverable source/code checkpoint for controlled continuation**, not a declaration that its generator architecture or visual output is accepted for production.
- The 0.8.6-dev checkpoint is currently documented with source archive SHA-256 `c1eceddf83c66579d54ba569480834c3542652e19a7ae68ea16c31da8ff677c6` and wheel SHA-256 `6b6748fbd28edf5f9fb272350eb8c68c0ae324ce7b8fbba00761105a193bb762`. The actual binaries were not found in the GitHub tree or the project Library source/checkpoint/release folders inspected on 2026-12-12. Treat these as checkpoint-reported identities until the exact bytes are retrieved and independently rehashed.
- G0 must distinguish: (a) historical recovery checkpoint; (b) modules approved for reuse; (c) algorithms rejected/experimental; (d) new V2.0 product acceptance. These are separate decisions.
- V2.0 §1.3 explicitly cancels seamless base-unit generation, base-unit tiling, repetition and export. Older project records requesting those functions are superseded. Do not reintroduce them unless the owner issues a new V2.0 revision.
- V2.0 §4.3 allows one selected reference image per generation by default. A/B/C/D/E are separate reference identities in the supplemental register, not a requirement to blend five styles. Future blending requires explicit user-controlled approval.
- V2.0 §6.5 states size bands overlap and must not be made mutually exclusive by guessing; classification must be reconciled with product dimensions/area-grade rules before implementation.
- V2.0 §5 requires raw-block constraints to participate during generation, including multi-condition single-stone fit, 3D feasibility, batch layout and failure handling. These must be separately represented in G1/G2/G4 acceptance, not reduced to a post-generation checker.
- V2.0 §7 has three separate quality gates (design, fabrication, construction delivery). G2/G3/G4 must retain this separation.


## G0 source-availability blocker — 2026-12-12
- The exact 0.8.6-dev source archive and wheel are not present in the GitHub tree or the project Library folders inspected. Their SHA-256 values remain checkpoint-reported only. G0 cannot independently reproduce source fixes or approve that candidate until the exact bytes are recovered from the original development workspace or provided by the owner.
- C/D/E original user-upload bytes are recovered and SHA-256 verified in the Library package. A/B exact hashes are verified from the 0.6.15 checkpoint. All five image binaries still need migration to GitHub and clean-clone rehash.
- G0 can proceed with read-only inventory/provenance work and exact ABCDE binary migration on a dedicated branch. No product-source edits or core generator changes are authorized.


## 2026-12-12 仓库建设更新（当前口径）

五张原图已逐字节导入 `references/originals/`，机器清单为 `references/originals/MANIFEST.json`。旧文中“原图尚未提交”的表述是本轮前的历史状态；以此更新、HANDOFF及最终远端commit为准。唯一图像基准和逐项视觉检查见 `references/README.md` 与 `governance/VISUAL-ACCEPTANCE.md`；协同控制见 `governance/CONTROL-MANUAL.md`。G0仍未通过。治理文档/原图迁移可依用户本轮仓库建设授权集成，不代表源代码基线批准。
