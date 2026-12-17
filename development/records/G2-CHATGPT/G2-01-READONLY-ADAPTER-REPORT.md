# G2-01 只读适配器与数据溯源技术报告
日期：2026-12-16
执行端：ChatGPT / Chat
分支：chatgpt/g2-core-20261216
代码提交：2de615f45b4f7119202179bc832ad6cb02e3fa23
验证：GitHub Actions Run #49708215220 — **SUCCESS**
状态：**G2-01 PASS（仅限本工作包）；G2 整体 NOT VERIFIED。**

## 1. 验证边界

本轮只读取 G0 已归档 geometry/report 和既有 CAD 边界样例，不调用生成器、不生成新铺装、不修改 G0 文件、不比较 A–E、不进行视觉验收。

## 2. 120m² G0 既有输出拓扑审计

输入：
- `development/records/G0-FIVE-JUNCTIONS/large/A-120m2-seed23-geometry.json`
- `development/records/G0-FIVE-JUNCTIONS/large/A-120m2-seed23-report.json`

| 指标 | 结果 |
|---|---:|
| 石材面 | 761 |
| 共享缝 | 2177 |
| 边界分段 | 107 |
| 规范端点节点 | 1524 |
| 四岔节点 | 0 |
| 面覆盖误差 | ≤ 0.001 mm² |
| 面重叠误差 | ≤ 0.001 mm² |
| 外边界 Hausdorff 漂移 | ≤ 0.000001 mm |
| 单面面积与 G0 报告最大偏差 | ≤ 0.1 mm² |

G0 原报告的节点度数分布为：4 个 degree-2 节点、1520 个 degree-3 节点。G0 原报告同时记录 `faces=761`、`unclosed=0`、`delta_mm2=0`、`local_pass=true`。

### 发现：旧节点编号复用

G0 归档 geometry 中，旧节点编号 760 和 761 各自关联两个不同端点坐标。独立 DXF 审计和回读并未因此失败，说明这是 JSON 中 legacy node identity 的复用问题，不是本轮发现的石材轮廓失效。

G2 适配器处理：
- 不再把旧 `edge.nodes` 编号当成全局唯一节点 ID。
- 以 G0 每条边的精确端点 XY 元组生成 canonical node ID。
- 不做坐标吸附，不移动、不平滑、不重建任何石材轮廓。
- 在审计结果中记录 legacy collision；不静默覆盖。

### 来源信息缺失时的拒绝策略

120m² geometry JSON 没有 `input_sha256`、`source_entities`、`spans` 和逐边 `source_interval`。因此：
- 可用于拓扑、面积、DXF 回读审计；
- 不允许将它伪装成带原始 CAD provenance 的完整 G1 生产请求；
- 自动化测试确认 `build_g1_boundary` 对此抛出 `MissingProvenanceError`。

## 3. 既有 CAD 来源映射样例

仅使用 G0-LIVE-REGION 中已经存在的 A / seed 43 固定输入结果。这里检查的是 CAD 原生边界来源映射，不是风格 A 的形态生成或视觉测试。

| 既有边界类型 | 面数 | 共享缝 | 边界段 | source entities | source spans | G0 local pass |
|---|---:|---:|---:|---:|---:|---|
| ARC | 38 | 89 | 30 | 4 | 4 | PASS |
| SPLINE | 38 | 89 | 38 | 4 | 4 | PASS |
| bulge | 38 | 90 | 32 | 1 | 4 | PASS |
| hole | 38 | 87 | 50 | 2 | 5 | PASS |

四种样例的 G0 报告均为 `diagnostic_only=true`、`production_released=false`。G2 将其 source_entities / spans / directed source intervals 转换成 G1 boundary request 结构，并由冻结的 `generation-request.schema.json` 验证通过。

报告中的 `chord_limit_mm=0.01` 作为 G0 原生采样器给出的保守上限记录；G2-01 尚未重新打开源 CAD 并独立测量每段曲线误差。该测量留给 G2-04。

## 4. 自动化测试与 CI

GitHub Actions Run #49708215220：
- G1 schema validator：PASS。
- G2 bridge regression：6/6 PASS。
- G0 120m² topology baseline / missing-provenance negative：PASS。
- ARC/SPLINE/bulge/hole G1 boundary request schema：4/4 PASS。
- Missing source mapping / source interval gap / more-than-two owners negative：全部按预期拒绝。
- Governance integrity：PASS。
- Recovery integrity：PASS。
- Governance unit tests：30/30 PASS。
- Named update attribution：PASS。
- Workflow overall：SUCCESS。

## 5. 未完成项与限制

G2-01 不证明：
- 原生 CAD 曲线已被本端独立重新求值；
- 生产容差值已经批准；
- 完整 G1 generation-result 已由实际产品运行时产生；
- 3D 厂家加工、整批排样或完整施工交付通过；
- 视觉验收或软件发布通过。

下一步进入 G2-02：将 G0 的 canonical nodes、唯一共享缝、边界段、面边界和邻接关系转换为 G1 规范拓扑对象，并以真实 G0 归档数据做语义校验。
