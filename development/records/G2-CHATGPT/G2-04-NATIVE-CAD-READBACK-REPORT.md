# G2-04 原生 CAD 曲线与来源映射独立回读报告
日期：2026-12-16
执行端：ChatGPT / Chat
分支：chatgpt/g2-core-20261216
代码提交：5dcfa7af8be4f4d334bc39e508082b5b8eab0a3b
验证：GitHub Actions Run #49711005491 — **SUCCESS**
状态：**G2-04 PASS（四类固定 CAD 诊断样本范围）；G2 整体 NOT VERIFIED。**

## 1. 范围与方法

本工作包只读取 G0 已归档原始 CAD DXF、source span 记录和对应 G0 geometry/report：
- 不调用 G0 铺装 generator；
- 不生成新铺装；
- 不运行 ABCDE 风格测试；
- 不修改任何 G0 原始 DXF、geometry、report 或 DXF 交付；
- 使用 ezdxf 原始实体求值 ARC / SPLINE / bulge / CIRCLE 孔洞曲线；
- 每个边界 source segment 对原生曲线取 257 个参数样本，计算曲线到 G0 保存 polyline 的最大距离；
- 同时复核 source entity handle/type/layer、span handle/part/kind/parameter interval、source interval 完整覆盖。

## 2. 原始来源完整性

四份源 DXF 从 `development/records/G0-LIVE-REGION/curves.zip` 原样提取。每份文件 SHA-256 同时匹配：
1. `curve-members.json` 中的原始 archive member hash；
2. 对应 G0 `solved/*/geometry.json` 的 `input_sha256`。

| 类型 | 原始 SHA-256 | Source entities | Source spans | 边界段 |
|---|---|---:|---:|---:|
| ARC | `c70e1f0f650975ea86ce1889e54f1e3fc47b80bfed29128f61f711940ffa8837` | 4 | 4 | 30 |
| bulge | `b32bcf447b31c89d9712c3dbb7f4492245cae195c39911d91db94163d3067b61` | 1 | 4 | 32 |
| 孔洞 | `7ed6b68bac0a855be42d5628d6435e1bcd0cdc748848317227728a29d100cd48` | 2 | 5 | 50 |
| SPLINE | `1bc2532ddcec3a89d3d4721c19a4269d0458fa294f20b0c2f6f70e6e63b1db87` | 4 | 4 | 38 |

四份文件的 source entity / span 顺序、参数域及原始句柄全部匹配；每条 source span 的 boundary intervals 连续覆盖其完整参数域，无 gap/overlap。

## 3. 独立曲线偏差测量

每一条边界段沿原生曲线参数域取 257 点，使用 ezdxf 原实体求值，再计算到归档 G0 polyline 的最短距离。

| 类型 | 最大实测弦差 | G0 记录上限 | 结果 |
|---|---:|---:|---|
| ARC | 0.0099683643 mm | 0.01 mm | PASS |
| bulge | 0.0099124184 mm | 0.01 mm | PASS |
| 孔洞 | 0.0099347315 mm | 0.01 mm | PASS |
| SPLINE | 0.0074296185 mm | 0.01 mm | PASS |

其他偏差：
- 所有 source interval 端点与 G0 保存顶点最大偏差：**2.9558577808e-12 mm**。
- 所有 source curve endpoint 最大偏差：**2.7284841053e-12 mm**。
- 原始 DXF SHA-256 全部匹配：PASS。
- 原始 source interval 全覆盖：PASS。

## 4. CI

GitHub Actions Run #49711005491：
- G1 schema validator：PASS。
- G2 bridge regression：13/13 PASS（含 G2-01/02、precision evidence、native CAD curve audit）。
- G0/G1 governance integrity：PASS。
- recovery integrity：PASS。
- governance unit tests：30/30 PASS。
- named update attribution：PASS。
- full workflow：SUCCESS。

## 5. 限制

这四份样本证明固定 ARC/SPLINE/bulge/hole 输入的原生来源映射和 0.01mm 弦差候选值可复核；不能证明任意客户 CAD、所有复杂 spline/ellipse、不同单位/坐标变换或实际产品运行时均通过。

G0 归档报告仍保持 `diagnostic_only=true`、`production_released=false`。本报告不将其升级为生产验收。

**G2-04 PASS 仅覆盖四类固定 CAD 诊断输入。G2-03 的生产容差政策仍有两项未决；G2 整体仍 NOT VERIFIED。**
