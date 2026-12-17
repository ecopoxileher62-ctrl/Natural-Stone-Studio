# G2 正式技术放行判定证据（2026-12-17）

执行端：WorkBuddy / WorkBuddy Windows。会话：NSS-WB-20261217-G2-FINAL。基线 main `f261eef396fa13eb0a0cf2dc68523c6c34df05e2`。

## 1. 用户裁定依据（2026-12-17，Issue #61 评论 7793605847 及后续分工裁定）
- 厂家荒料及加工参数由用户在实际项目中按使用要求自行输入，不提前预设，不要求开发阶段取得真实厂家原件作为通用软件技术放行前置条件。
- 开发端区分用户声明参数、测试夹具与真实供应商认证；验证输入完整性、单位、范围、净尺寸计算、2D fit 及失败语义；缺失必填参数不得静默猜填。
- 历史 seed23 来源缺件保留，停止无新线索搜档；任何新的独立 120m² 基准必须单独登记并真实运行，绝不冒充 seed23。
- 九项容差及真实生产运行集中验证，不重开 ABCDE 形态研究；WorkBuddy 自主技术放行，G2 PASS 后进 G3。

## 2. 三项放行输入（本次全部实测，非引用旧状态）

### 2.1 九项生产精度容差——已批准 v1.0
- 批准政策：`research/g2_chatgpt/precision-approved-policy.json`，policy_id `NSS-G2-PRECISION-APPROVED` / version `1.0.0` / status approved。
- 九项值与证据矩阵候选完全一致（未放宽、未改数）：snap 1e-6、endpoint 1e-7、chord 0.01、closure 1e-6、intersection 1e-6、area 1e-5mm²、angle 0.15°、window 140mm、min seam 0.01mm。
- 证据：G2-03 12 组 full-factorial 敏感性；G2-04 四份原始 CAD 257 点回读（max chord 0.0099683643mm）；G2-13A/C 四夹具审计（153 面 5–8 边、共享缝端点残差 0、max chord 0.004945567mm）；120m² A seed23 761/761、61m² 389/389 保持 5–8 边。
- 保持硬门不变；原始 bulge 一个 9 边例外保留为不可晋升，不 clamp、不改计数。裁定详见 `G2-PRECISION-ADJUDICATION-20261217.md`。

### 2.2 独立 120m² 基准——真实运行，非 seed23 归档
- 基准目录：`G2-120M2-BASEMARK-20261217/`，basemark_id `G2-BASEMARK-A-16766x7153-SEED23`。
- 冻结 G0 五风格 d15 引擎，A / seed=23 / 16766×7153mm = 119.9272m²，单次 `generate()`、无 recover、无 seed scan。
- 产物为全新执行：`construction.dxf` SHA256 前缀 `366249b8`，与历史归档 `A-120m2-seed23-construction.dxf`（`0f9cc88b`）不同；network/geometry 亦不同。确定性几何一致是冻结引擎同 seed 的预期，但文件是独立新生成、独立登记、独立时间戳。
- 硬门实测：local_pass=true；761 面、2177 条唯一共享缝、761 编号；circular_edges 直方图 5:64 / 6:162 / 7:207 / 8:328（全在 5–8）；unclosed=0；duplicate_mm=-9.3e-10；delta_mm²=0；四岔=0；DXF 结构审计 pass=true（图层色 4/251/7、边界闭合、缝单向唯一、编号唯一）。
- 首次尝试 seed=20261217 用引擎默认 budget=82s 超时（执行超时保护，非几何参数），失败样本保留于 `G2-120M2-ATTEMPT-SEED20261217-TIMEOUT/`；仅将超时上限提高到 450s 重跑，未改几何/阈值/风格/seed。

### 2.3 用户声明生产输入——完整性 PASS，供应商认证独立
- 采用示例声明（1200×600×100 荒料、usable 1170×570×60、kerf 5、allowance 10、厚 30、qty 240、user 厂家与规格号、四项 stone limits），经 `user_declared_input.assess_user_declared_input`：`user_input_completeness_status=PASS`、`user_missing_fields=[]`、`user_failures=[]`、`stone_limits_status=PASS`。
- 供应商文件字节/真实性独立标记 `vendor_data_status=NOT VERIFIED`，不作软件技术放行前置。真实工程加工认证仍由用户在实物使用中负责，不冒充厂家证明。

## 3. 放行判定（g2_release.evaluate_release，实测）
- decision = `PASS`；g2_technical_pass = `true`；blockers = `[]`。
- geometry 八项检查全 true：generator_local_pass、closure_zero、area_conservation、no_duplicate_seam、no_four_way_junction、effective_edges_min5、effective_edges_max8、dxf_structural_audit。
- 容差政策绑定：policy_id `NSS-G2-PRECISION-APPROVED`，version `1.0.0`，sha256 `37688431fb01b5f715cf612b96ee11172107cdda91043e80d410de4575762e56`。

## 4. 明确边界（不虚假放行）
- 本放行是 G2 **技术门**：软件侧来源/拓扑/容差/生产入口/真实运行/失败语义证据齐备。
- 不声称最终视觉验收（G4）：用户需对照原始 ABCDE 逐图认可。
- 不声称施工/加工实物验收（G5/用户）：3D 切割与批量排样属 G5；厂家实物裂纹、色差、隐蔽缺陷由厂家检验。
- 不声称完整软件安装/发布验收（G6）。
- 上述未验证项不计入 G2 放行条件，也不被本判定标记为通过。

## 5. 结论
G2 技术门 **PASS**，据此进入 G3（通用核心生成引擎与几何质量），依据总纲与路线图 Phase 3 推进；G0/G1 冻结资产、ABCDE 形态、原图、阈值未改动。
