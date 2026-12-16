# G2-06 集成回归与技术放行报告

日期：2026-12-16  
执行端：ChatGPT / Chat  
会话：ChatGPT-Chat-G2-20261216-02  
分支：`chatgpt/g2-core-20261216`  
基线：`260e1203e338d7c08b46dbf0266ff9d30426854b`  
状态：**IN PROGRESS — 集成回归已实现，等待 GitHub Actions 实际执行。G2-06 与 G2 整体暂不放行。**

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

## 4. 实际验证状态

本报告创建时，GitHub Actions 尚未执行本次新增集成测试。当前结果记为 **PENDING / NOT VERIFIED**。  
此前 G2-01～05 的各自 CI 结果仅作为既有证据引用，不替代本次 G2-06 集成回归。  
首次 CI 若失败，仅允许最多两轮有根因证据的定点修复；不得无限重试。

## 5. 放行条件与后续边界

G2-06 需在真实 GitHub Actions 中通过新增 10 项集成测试、现有 G2 测试、G1 schema、治理完整性、恢复完整性及署名覆盖检查。

即使该回归通过，也不能凭诊断夹具宣称真实厂家数据、生产引擎 runtime、任意客户 CAD、3D 切割或整批排样通过。若生产端点/真实输入仍缺失，G2 总体状态继续标记 NOT VERIFIED，G3 不自动放行。
