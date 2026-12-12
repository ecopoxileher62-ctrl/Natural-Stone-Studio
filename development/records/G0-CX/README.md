# #5 · 0.8.6.dev0 只读审计与交接

Codex / Codex Cloud / G0-CX-297682a3 · 2026-12-12 16:00 UTC
任务 G0-SOURCE-AUDIT，关联 #1、#5、#6。分支 codex/g0-086-audit，base d433b2e98cafb41e0f3445049e845fe9d3573c09。最终提交、PR、远端复核和释放写入权见 #5 最新交接评论。署名 development/updates/G0-SOURCE-AUDIT-Codex-01.json 列全部路径。更新仅限审计证据和状态索引，无接口、数据迁移或批准变更。

**建议总工保留恢复包，暂缓基线晋升。** G0 NOT VERIFIED。V2.0 §4、6、14、15 和 DECISIONS.md 仍有效。用户本次仓库同步要求沿用 #23，未授权更改产品或任何门限。

## #1 复用、替换与拒绝建议（待审）

|项目|本轮结果与证据（路径相对恢复源码 natural_stone_studio）|建议|
|---|---|---|
|P0-1 路线隔离|静态 PASS。__main__.py:89–105,118–139 内置走 visual_baseline.generate，未选 global_dual_optimizer。两路最终检查 FAIL，见下。|保留隔离测试，拒绝以几何实验或已取消的无缝单元作为正式引擎。|
|P0-2 排序|visual_baseline/generator.py:149–151,205–246,339–376 有档案且无荒料时，面积≥30 m² 才启用参考排序，四岔、少边、角度/长宽、凹陷/颈部在前。荒料另有排序。core/reference_similarity.py:105–125 形态/方向/邻居度权重 70/20/10，缺项重新归一。方向是边方向，邻居度不证明咬合。自定义 __main__.py:204–215 按超限与检查排序，261 才算相似度。core/candidate_portfolio.py 仍为几何筛选。|可复用特征测试。完整排序 FAIL，缺全路线参考约束及独立缝节奏证据。拒绝将综合分当作硬门或人工验收。|
|P0-3 SHA 分流|历史身份测试 PASS。core/style_preset.py:94–125 按目录 SHA 重载内置档案，改名不串图。probe.txt 实测当前 A–E 对该 A/B 查询均为 None，A-r2、B-r2 内置适配 FAIL。|复用哈希校验思路。替换旧目录、缓存及档案绑定，按当前 SHA 独立重学并复核，不给旧档案加别名。|
|P0-4 审批|CLI 预设拒绝、显式审批、摘要错配及库完整性用例 PASS。core/style_preset.py:126–139 信任持久化审批标志或本次授权；core/reference_library.py:188 另有 allow_unreviewed 参数。ui/paving_window.py:706–784 有独立判断。|保留拒绝测试。统一审批来源与低置信度全入口保障 NOT VERIFIED，需复核保存后档案变动与审批失效。未操作 GUI，未批准当前档案。|
|P1-1 历史排序|generator.py:62 的 semantic_edges=False 适配器测试 PASS。独立语义边检查仍存在。历史 A 几何摘要 FAIL，B PASS。|保留原断言及独立几何检查，禁止更新期望值掩盖差异。|

## 可复现失败与边界

1. inspect.txt 为直接调用最小复现。__main__.py:39 在读取参数内容之前即抛出 `NameError: name 'style_id' is not defined`。118 的局部变量不在被调函数作用域，165、204 两调用点都没传值。与图、坐标和 seed 无关。未执行完整 CLI 生成。建议放行后显式传递已解析身份，回归两分支及 40 块边界。引入提交未定位，未修复。
2. 历史单测仅复现归档行为，不作视觉基准。4000×3000 mm，原点 (0,0)，未指定 seed，未传 profile。A 1022/14块/51缝，期望 55bd30aa88175078322362003caca69e4eb8b08144742fb3155dda2bbc6258e5，实际 28cdabcd8b3f33f6a431033c9e1c3193ba088971feec2588f352dd1d717c3836。B 1021/12块/45缝摘要一致。两者独立闭合检查无错误。base、alt、single.jsonl 各行保存归档图哈希、seed、标记、石块与共享拓扑（几何为 WKB 十六进制）。Shapely 2.2.0/GEOS 3.14.1、2.1.2/3.13.1 和主环境 OPENBLAS_NUM_THREADS=1 结果一致。缺期望几何逐点对照，原因与引入版本未定位。
3. probe.txt 逐张核实原始 SHA。A-r2、B-r2 分开自动分析为 linework，组件 89/27，分割置信度 0.75/0.7268，均需人工复核，未经审批解析器拒绝。原始分析 JSON 仅供审计，不能作为已批准档案或相似度。CDE 只查身份。未运行 120 m²、全套回归、构建、GUI、加工、出图或视觉验收，均 NOT VERIFIED。

## 复跑与交接

从审计分支根目录先运行 `bash development/records/G0-CX/run.sh`。Linux Python 3.12.14，需可装 PyPI 依赖。脚本汇编本轮分步命令，复跑目录由 mktemp 创建，失败返回非零。requirements.txt 为审计环境版本（OpenCV headless 代替桌面包），非产品锁。pytest.txt 和 compare.txt 均为 50 PASS / 1 FAIL，非历史报告的 67 项。治理起步 22 PASS；恢复 SHA/CRC、223/223 和 64/64 PASS，原包位置和哈希见 recovery/README.md。SHA256SUMS 在本目录核验脚本和证据。

lineage.txt 按 25 份内嵌清单从 0.6.92 到 0.8.6 列出逐路径旧/新 SHA（- 表示缺项，首版为起点）。0.8.5→0.8.6 清单 216→223，生成器和档案变动，摘要测试文件未变。清单不能证明整个包的祖先关系。main 仅有这对恢复包，查询 Releases 无附件可取。migration/BINARY-INTEGRITY-AUDIT-ROUND1-2026-12-12.md 的旧包摘要不足以重建文件。#3 仍需补齐获准入库的历史原件及清单，#5 仍欠跨包字节比较和失败定位。请总工在 #6 审查上述矩阵，不推进 G1。

下一端核对 #5、未合并 PR 和写入权，先复现上述两失败，再对照原环境依赖与期望几何。审核前保持 draft。回滚可关闭未合并 PR，合并后以新署名 PR 更正，保留历史日志及原包。远端核验后释放本批写入权，工作树及未上传情况以 #5 实测回帖为准。

新隔离环境已执行 run.sh，复现两项失败。三份几何、身份分析和清单差异与分步运行逐字节一致。setup.txt 为安装和核验日志，pytest 文本去除行尾空格。
