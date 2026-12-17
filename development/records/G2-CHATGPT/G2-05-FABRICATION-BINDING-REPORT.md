# G2-05 原料规格与加工请求绑定报告
日期：2026-12-16
执行端：ChatGPT / Chat
分支：`chatgpt/g2-core-20261216`
状态：**DONE / PASS（请求/结果绑定与诊断适配范围）；真实厂家加工仍 NOT VERIFIED。**

## 1. 目标与保护边界

G2-05 将 G1 中的厂家原料规格、石材限制、单块适配、厚度加工、批量排样和综合加工门连接成可审计的请求/结果链。

本工作包：
- 复用 G1 Engine Port v1.0 原合同，不修改 `architecture/G1/**`。
- 复用 G0 已有二维 1200×600 mm 原料验算证据，不运行 G0 generator。
- 不重生成 ABCDE、不修改 G0 几何/DXF/风格、不改变 G1 已验收接口。
- 不将历史 0.8.6 试算输入当作供应商数据。
- 不实现 3D 切割算法或整批 nesting optimizer；只核验它们的输入/输出绑定与失败语义。

代码：
- `research/g2_chatgpt/fabrication_binding.py`
- `research/g2_chatgpt/test_fabrication_binding.py`

## 2. G1 原合同审计结果

### 2.1 Generation fabrication payload

`generation-request.schema.json` 的 `fabrication` 要求 `spec_revision`、`stock_specs`、`stone_limits`，但：
- `stock_specs` 数组没有 `minItems: 1`，空数组可以通过 schema；G2 适配器将其判为 NOT VERIFIED。
- StockSpec 仅强制 `stock_id`、毛料 `length_mm/width_mm/height_mm`；可用尺寸、库存数量、kerf、allowance、成品厚度、加工工艺、切割方向、旋转/镜像等字段均可缺失或为 null。
- `stone_limits` 的全部字段均可缺失或为 null。G2 将用户要求同时支持的四项核心限制列为完整输入门：`maximum_area_mm2`、`maximum_length_mm`、`maximum_width_mm`、`minimum_effective_width_mm`。未提供时不能宣称完整约束已绑定。
- `vendor`、`specification_code` 可缺失或为 null；schema 没有供应商原始规格文件 SHA、文件引用、核验人/时间或验证状态。

### 2.2 Generation result binding

G1 generation result 的 `input_binding.request_sha256` 回显完整请求摘要，因此摘要覆盖整个 `fabrication` 对象（包括 `spec_revision`、所有 stock_specs 和 stone_limits）。但 result schema 没有单独的 `fabrication_spec_revision`、`stock_specs_sha256` 或 `stone_limits_sha256` 字段。

G2 不改 G1 schema；诊断适配器另外生成 sidecar 摘要，分别记录：
- fabrication 对象 JCS SHA-256；
- 每个 stock spec 的 JCS SHA-256；
- stone_limits 的 JCS SHA-256；
- 可选供应商证据 sidecar 的 JCS SHA-256。

结果必须回显与登记请求一致的 RFC 8785 request_sha256，并逐项匹配项目、边界、风格、seed、grade mode 和 tolerance-policy 绑定字段。若 QA fabrication=PASS，但原料输入不完整、供应商证明缺失、请求为 diagnostic_only 或 tolerance policy 非 approved，适配器拒绝该 PASS。

### 2.3 Operation schema gaps

- Operation StockSpec 支持 `usable_outline`，generation StockSpec 不支持；因此非矩形可用荒料面无法通过 G1 generate 请求表达并与后续 nesting 完整绑定。G2 检测此差异，不静默丢弃。
- `evaluate_piece_fit` 同时有每种 stock 的 kerf/allowance/rotation/mirror 和全局 cutting_policy 的同名字段。G2 要求两侧一致；冲突即拒绝，不猜优先级。
- `evaluate_3d_cut` 的 process kerf 必须与绑定 stock kerf 一致；请求方向必须同时属于请求允许方向和 stock 允许方向。
- `material.machining_allowance_mm` 是厚度/竖向加工余量；不能与二维 `stock.allowance_mm` 混用。
- `nest_batch` 的 nesting_policy kerf 必须与每种 stock kerf 一致；结果中的 quantity_available 必须逐项回显请求库存，quantity_used 必须等于该 stock 实际 placement 数且不得超过库存。
- `validate_fabrication` 请求可要求 `vendor_data_completeness`，但结果 schema 没有独立 vendor_data_completeness_gate；G2 在 sidecar 保留该子检查，并阻止供应商数据未核实时的 overall PASS。
- `minimum_neck_width_mm` 可出现在 piece-fit 请求，但结果 schema 只有 `effective_width_mm`，没有独立 neck-width 测量字段。若请求要求最小颈宽，G2 不允许仅凭 effective_width 冒充颈宽验证；该结果保持 NOT VERIFIED。
- `validate_fabrication` 结果没有逐项回显输入 report IDs；外层 request_sha256 绑定完整报告 ID 列表，sidecar 继续记录其登记摘要。

## 3. 原料尺寸与余量口径

G0 收尾 README 记录了 1200×600 mm 二维单块原料验算通过，但这只证明既有 G0 阶段的指定二维尺寸门，不代表已取得某家供应商的毛料/可用尺寸、锯缝或工艺证明。

历史 `AB-VISUAL-RESTORE/P09-LOSS.md` 明确说明仓库当时没有核实的供应商锯缝、修边和方向限制。历史 0.8.6 测试输入为每侧 kerf 5 mm + trim/allowance 10 mm；`p09_stock_loss.py` 将其标记为 fixture-only，并沿用旧 Stock.usable() 的每侧计算：

```text
usable_length = gross_length - 2 × (kerf_per_side + trim_per_side)
usable_width  = gross_width  - 2 × (kerf_per_side + trim_per_side)
```

G2 只把此公式作为 `legacy_per_side_formula_candidate`，用于缺少显式 usable dimensions 时给出诊断参考；结果强制标记 NOT VERIFIED，不能代替供应商确认。若请求已提供显式 usable_length/usable_width，则直接使用该可用尺寸，不再二次扣减 kerf/allowance。可用高度必须独立提供，不能由二维余量推算。

## 4. G2-05 适配器实现

`fabrication_binding.py` 提供：

1. RFC 8785 request envelope 摘要重算、request_id/operation/request_sha256 回显核对，并可与持久化登记摘要比对。
2. generation request/result 的项目、边界、风格、seed、grade mode、tolerance-policy 与 fabrication 请求摘要绑定。
3. stock_specs 毛料/可用尺寸、kerf、allowance、厚度、库存、工艺、方向、旋转/镜像和供应商证据完整性检查。
4. 四项核心 stone_limits 同时存在性/有效性检查；额外支持 minimum_neck_width 和 maximum_aspect_ratio 的保留与摘要绑定。
5. piece-fit 结果 stock ID 完整回显、stock/policy 重复字段一致性、实际多边形 containment 方法、placement 和有效宽度检查。
6. 3D-cut 的 stock ID、原料高度、成品厚度、可用高度、工艺、kerf 和切割方向核对。
7. nesting 的 stock inventory、数量回显、placements/unplaced 精确分区、库存上限、面积/损耗/利用率摘要一致性检查。
8. validate_fabrication 的 spec_revision、所需子检查、报告 ID 与供应商数据门核对。
9. 未知供应商、未知可用尺寸、未知厚度、未知库存、未批准 tolerance 或缺少 neck-width 独立指标时 fail-closed，不输出生产 PASS。

所有正向供应商凭证只存在于明确标记的 synthetic unit-test fixture；不是现实供应商文件。

## 5. 回归结果

GitHub Actions Run #49715515754（commit `f3b3802a2e08c03b1bf41f9cfde1fcec69e7e324`）：
- G2 bridge / precision / native CAD / fabrication binding：49/49 PASS；
- governance unit tests：30/30 PASS；
- G1 schema validation：PASS；
- governance integrity：PASS；
- recovery integrity：PASS；
- named update attribution：17 个署名日志覆盖 43 个变更路径，PASS。

该 CI 验证的是合同适配器、请求/结果绑定与 fail-closed 规则；不是 G1/G3 生产引擎执行，也不是实际厂家切割或排样验收。

## 6. 当前结论与阻断

**G2-05 DONE / PASS（诊断绑定合同范围）。**

仍然 NOT VERIFIED：
- 未提供真实供应商原始规格书/可用尺寸/锯缝/修边/方向限制；
- 未提供供应商证明文件及其可追溯 SHA；
- 未在真实产品 runtime 执行单块 2D fit、3D cut 或批量 nesting；
- G1 generation StockSpec 尚不能携带 polygonal usable_outline；
- G1 piece-fit result 尚无独立 neck-width 指标；
- G1 validate_fabrication result 尚无专用 vendor-data gate。

因此，不能把本阶段报告写成“真实厂家加工通过”，也不能将 1170×570 或 1200×600 的历史/试算尺寸升级成通用厂家默认值。

## 7. 下一步

进入 G2-06：把 G2-01～05 的适配、拓扑、来源、候选精度和加工绑定组合成一次可复现集成回归；验证失败语义和不可晋升规则。仍不重跑 G0、不生成 ABCDE、不修改 G0/G1 冻结资产。G2 整体放行前，G3 继续 BLOCKED。
