# G3 / G2-27：同一原始 CAD 多外轮廓有界真实诊断

状态：`PASS_DIAGNOSTIC_SCOPE`。不是 G3 整门通过，不是生产放行，也不是视觉/施工验收。

## 目标与边界

一个原始 DXF 含两个不连通外轮廓，其中第二个含一个孔。诊断证明：

1. 同一原始文件可分为两个独立、无重叠的 G1 region boundary。
2. 每个 region 只选择自己的原生 entity handles，孔归属其外轮廓。
3. 两个子请求保留完全相同的原始 `source_asset_sha256`。
4. 冻结 G0 每区域真实执行一次，共 2 次，无重试、无 seed sweep。
5. 子结果经 G1 v1.0 schema 与语义校验后组合为原生 CAD，并 DXF readback 成功。

未改冻结 G0/G1/APP 文件、ABCDE 原图、风格参数、质量门槛、容差政策或已验收布局。

## 实测

- 原始源 SHA-256：`be156527ef86824c9870c773a54528ef6c96f510def1da69e6bb55d6bfa130cf`
- 分区：3 个闭合环（2 外环 + 1 孔），2 个 region，`source_origin_mm=[0,0]`
- region 1：seed 43，4 个 handles，38 面 / 90 共享缝，`g0_local_pass=true`
- region 2：seed 44，5 个 handles（含孔），26 面 / 55 共享缝，`g0_local_pass=true`
- G0 调用总数：2，两个子请求 `diagnostic_only=true`，`production_released=false`
- 组合 DXF：`combined-network.dxf`，layer counts `0A-景观主线=9`、`OF-填充=145`
- readback：`ezdxf` 重开成功，`$INSUNITS=4`，图层实体计数与 batch manifest 一致
- 两个 G1 结果请求摘要见 `summary.json`

## 原生视图机制

冻结 G0 一次读取 modelspace 全部实体，不能原生按 handle 选择。G3 不修改冻结 G0，也不伪造 source digest：

- 每个 region 从原始字节删除未选中实体，生成一个精确选中原生视图 DXF；
- 视图保持原 handle、layer、canonical DXF 几何 tag、参数域和原世界坐标；
- worker 用原始 resolver 字节复验 G1 boundary；视图只控制 G0 可见实体；
- `_native_view_bytes()` 和 `verify_region_native_view()` 任一不一致即 fail-closed；
- 结果中 `input_sha256` 允许为视图 SHA，但 `source_sha256` 与 G1 boundary 仍绑定原始源 SHA。

视图不是替代源资产，不与 supplier / 厂家资料相关，不提升生产状态。

## 失败样本

开发过程中如实保留 5 组失败/未验证批次：

- `failure-attempt-01.json` / `batch-attempt-01-failure`：host 未把 region view 传给批次内 parent preflight；
- `failure-attempt-02.json` / `batch-attempt-02-failure`：传入证据字典而非路径；
- `failure-attempt-03.json` / `batch-attempt-03-failure`：视图世界坐标与 G1 原点转换理解不一致；
- `failure-attempt-04.json` / `batch-attempt-04-failure`：同上，顶点投影不匹配；
- `failure-attempt-05.json` / `batch-attempt-05-unverified`：两区域真实生成已成功，但验证脚本因 fixture 字节含 ezdxf 时间戳/GUID，重复准备后源 SHA 变化而拒绝自证。

最终脚本固定时间戳、GUID 与写库版本字符串，源 DXF 字节可重复；随后单次最终真实运行 PASS。失败样本未删除，未改写为 PASS。

最终证据：`summary.json`、`SHA256SUMS.json`、`batch/`。
