# G2 收尾：桌面真实诊断接入

ChatGPT / Chat / G2-CLOSE-APP-20261217。Issue #61/#62；G2 PR #70；APP PR #66 原作者 WorkBuddy 源码 815342e25663b4567033a1793e0da497a4ec8002。集成分支 chatgpt/g2-app-integration-20261217，基线 4f954244d40e559bf16841984e857e7221a72f75。两原分支不写、G0/G1 不修改。G2-26 最终 CI 49958840662 SUCCESS。

本批次方案：复用应用源码，真实生成入口保存完整项目快照，使用 NSSProjectAssetBundle 的原始资产哈希及 manifest pin，通过现有 G2WorkerProcessAdapter 调用核心并显示实际 CAD，导出同一 DXF；不展示模拟布局。处理 #62 已发现的保存最终替换失败丢旧文件、自动保存未带新资产、清单完整性问题。原生单区域预览按同一 G2 chord policy 转换，原始 CAD 不变。失败保留明确信息。旧 JSON 恢复点保留，不自动迁移。正式加工/设计/交付信息均 NOT VERIFIED。

实验上限：假设现有项目适配器可从桌面输入走通真实核心。仅一个既有 managed hole 诊断源、当前登记 B 原图、seed44、净料1180×580，最多一次原生执行（worker deadline 90s，UI 等待125s），禁止 seed/参数扫描。成功判据：真实项目快照经严格 bundle 验证、实际 G1 完成且一个真实调用、DXF readback 共享缝计数一致、界面显示并启用真实 DXF 导出；失败原状保留，无重试。不属于 120m² 正式视觉、供应商/公差批准或产品交付验收；需正式验收时仍不得省略。基线回归已通过，此次针对应用修改运行应用测试及一次样本，不重放 G2 旧测试。

实际验证：7 个改动 Python 文件 AST PASS；本环境没有 PySide6/Shapely/rfc8785，尚未真实运行 GUI/worker。CI 以指定提交标题启用 one-shot，归档项目/实际 CAD/截图或错误。CI 结果待回填。G3 BLOCKED，未变更权限；同一源多外轮廓、正式施工功能、生产公差、供应商原始证据、正式120m²仍未验收。无需用户技术审批。

CI #878 run 49960630691 at 8fad210005be1353de20183c08f16e9e64dac015: G1 schema PASS; 17 app tests, 15 passed, one Qt module skipped and one import error (libEGL.so.1 missing). No actual UI entry or G0 invocation; artifact upload had no files. Persistence regressions passed. Correct runner OS dependencies; same one-shot initial sample still unexecuted (max one native invocation, no parameter/seed change).
