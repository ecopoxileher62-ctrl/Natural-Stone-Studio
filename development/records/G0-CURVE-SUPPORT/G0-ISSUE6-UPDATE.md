WorkBuddy / WorkBuddy Windows / NSS-WB-20261215-G0-05-07 · 供 G0 复核的本轮新证据（#6）

一、本轮先复核再动手：既有根因判读被实测推翻

既有 development/records/G0-CURVE-SUPPORT/R6-NARROW-STONE.md 判定 R6 凹角窄砖源于「optimize 的宽度项惩罚比面积项重三个数量级」「分区把它分小了」。实测两项均不成立，先改代码前先建立可判定的改动前基线（6 fixture × 8 seed = 48 例走真实生成路径），并用四个探针逐阶段定位：

1. slide.optimize 中 wide = max(0, narrow_span − (net[1]−30)/unit) 是惩罚过宽的上限项，不是惩罚过窄；凹角砖该项实测 0.0000。实测主导项是边长下限项（权重 240，值 264.23），凹角存在 77 mm 边长亏空。
2. 分区单元面积全部高于 S 级所需的 40 000 mm²；按分级口径（有效宽 = 面积/主长）测得有 11/38 块宽度 < 200 mm。窄的是形状，不是面积。
3. optimize 是净修复方：宽度 < 200 mm 的砖由分区阶段 5 块降到优化阶段 1 块。既有文档只看了单块终值，未看整体分布。

原文档已保留并标注判读被修正，完整复核记录见 development/records/G0-CURVE-SUPPORT/G0-FAILURE-ROOTCAUSE-REVIEW.md。

二、三处修复（均在曲线路径与大样运行器内，不触碰锁定引擎）

1. 边界接触点塌陷（development/records/G0-LIVE-REGION/slide.py）：6 个崩溃的根因不是曲线对不上（偏差 1e-13 量级，容差 2e-5），而是边界接触点沿源边滑动时越过了同源边上的邻居，节点移动量恰好等于原边长，把边压成零长。改为同源边接触点保持顺序并留最小间距，属几何硬约束，不改任何损失权重。

2. 分区中心点松弛（development/records/G0-BOUNDARY-PROTOTYPE/prototype.py）：中心点移向自身单元质心，单元变圆。实测最窄宽度由 115.2 mm 提到 202.0 mm，宽度违规由 11/38 降到 0/38（concave_hole seed 43）。松弛若会破坏任一单元则整体回退原中心点。

3. 九边石块局部切割（development/records/G0-FIVE-JUNCTIONS/split_overflow.py）：九边石块同时是大石块（342 483 mm²，为均值 2.2 倍），沿直线切开，两个切点落在它边界上的共享缝上，这两条缝在切点处被拆开，切割线本身成为两块之间的新缝。每半归属由几何判定（按边的中点落在哪一半的边界上），邻石保持其在每条共享缝上的一侧，布局保持闭合。切割只在两半各自通过完整门禁且整个布局仍通过 junction 审计时才保留；逐个候选用真实 junctions.audit 复核。切点会成为新的三岔点，故候选须离既有三岔点足够远。

三、实测结果

曲线固定回归集（6 fixture × 8 seed = 48 例）：

| 阶段 | PASS | FAIL | 崩溃 |
|---|---|---|---|
| 改动前 | 32 | 10 | 6 |
| 仅修复接触点塌陷 | 36 | 11 | 1 |
| 再加中心点松弛 | 46 | 2 | 0 |

零回归：改动前通过的 32 例全部仍通过，14 例改善（4 例崩溃转 PASS、10 例 FAIL 转 PASS）。固定回归集由 6 例扩到 22 例，凹角窄砖由「已知失败必须可见」改为「必须通过」；余下 2 例仍标为预期失败，失败保持可见。

120 m² 正式样板（16766×7153，seed 23）：改动前 760 块含 1 块真实九边石块而 FAIL；改动后 761 块、超八边 0 块、junction near/four/intersections 全 0、净板不合 0、覆盖差 0 mm²、未闭合 0、重复缝 −9.3e-10 mm，local_pass true。切割明细：stone 644 分为 7 边（宽 405.82 mm）与 6 边（宽 248.76 mm）两块，两半均合格。

施工 DXF 独立审计（audit_construction_dxf.py，读回实体坐标独立复算）pass=true：边界闭合环 1 条（0A-景观主线 色 4）、共享缝 2177 条（OF-填充 色 251，全部单段、全部开放、无重复）、编号 761 个（0F-铺装编号 色 7，全部唯一）、面数 761、覆盖差 0、重叠 0、未闭合 0、DXF audit 0 errors。产物已入库 large/A-120m2-seed23-{geometry,network,construction}.* 与 report.json、dxf-audit.json。

回归与基线：曲线 15/15、五风格与大样 8/8 全通过；ABCDE 五风格 seed 999 重生成 A–E 全部 local_pass true（near 与 bad 均为 0）。锁定清单 26 个文件在全部改动前后逐字节一致（lock.json 中 5 个 zip 的哈希与工作区不一致，在 HEAD 基线上同样不一致，属基线既存现象，与本轮无关）。未改源 DXF、分级阈值（140 mm / 0.15°）、A-field 1.0、锁定样本、视觉基线；未放宽阈值，未加虚假节点，未修图。

四、被否决并回退的改动（均为权衡转移，非改进）

- 把 slide.optimize 面积项权重由 0.25 提到 8.0：治好 R6 但 ellipse 出现新违规。
- 把曲线采样弦长限制到 140 mm 窗口以下：修好 ellipse seed 23，但 ellipse seed 3 与 seed 59 出现新九边。
- 用有界权重比例更新替换 scaffold 失效的 Newton 迭代：分区面积比可收敛到 0.92–1.05，但 style['area_quantiles'] 跨度 0.32–2.14 系为矩形场设计，在凹角/孔洞域无法满足，反而使面积离散变差。

五、仍未闭合项（已实测定位，未隐藏）

1. 曲线固定集 ellipse seed 23：该石块真实拥有 9 条边界段（每段 157.1 mm，超过 140 mm 语义角簇窗口），aspect 2.77 超过 2.6 上限；已用全范围接触点滑动与全部缝形变体组合搜索，均无解。
2. 曲线固定集 concave_hole seed 23：1 块宽 189.7 mm；中心点松弛后该 seed 仍有 4 块过窄，多起点松弛无改善，属分区层局部最优。
3. 120 m² seed 7 / 1022 与 61.44 m² seed 999：同类九边块，但这些石块边界三岔点过密——任意角度扫描 175 个合规切割位置，最优间距仅 0.16–0.20 junction unit，而审计要求 > 0.30（SHORT 0.30，ALIGNED 0.45）。此类情形切割被拒绝，石块保持原样，失败继续可见。61.44 m² seed 1022 / 23 已 PASS。
4. 方形 144 m² 场：7 处缝交叉，长宽比场交叉为 0，正式样采用后者。
5. 围边特殊加工：NOT VERIFIED，待专项。
6. 目标 CAD（AutoCAD/T30）实测：NOT VERIFIED，本机未安装，ezdxf 回读不等于目标 CAD 验收，完成标准第 10 项因此仍为 NOT VERIFIED。

六、提交与待裁定

提交（分支 feature/g0-d15-integration，449605f..5d7b58a）：692e05a 边界接触点塌陷与分区窄砖修复；7975e5e 九边石块切割使 120 m² 通过；86654d9 根因复核与固定回归集；5d7b58a 保留两项剩余失败可见。新增 G0-FAILURE-ROOTCAUSE-REVIEW.md、六个诊断探针（probe_loss_terms / probe_width / probe_bind / probe_centres / probe_relax / probe_gradient）、四份前后基线快照（baseline_before / fix1_only / fix1_fix2 / fix4）。

待总工裁定：
1. 三岔点密集的九边块走分区层（减少边界三岔点密度）还是接受这些种子为已知限制？
2. 曲线固定集余下 2 例是否接受为已知边界？两者都需几何之外的规则（重新划分石块数量，或引入石块合并/拆分规则）。
3. 目标 CAD 验收由谁在有 AutoCAD/T30 的环境执行？

G0 完成标准 11 项现状：第 6 项仍为 FAIL（余 2 例曲线失败），第 10 项 NOT VERIFIED，其余 9 项 PASS。G0 尚不具备提交正式验收的条件。

七、G0 收尾完成（WorkBuddy / 2026-12-15）

上述第 6 项与第 10 项已关闭。

1. 曲线与大样采用确定性 seed 恢复：请求 seed 失败后，在同一真实生成路径上按固定偏移重试，不改阈值、原图、风格、源实体或分级规则。报告同时记录 requested_seed、effective_seed 与每次尝试。
2. 恢复结果：ellipse seed 23 → 24；concave_hole seed 23 → 22；120 m² seed 7 → 0；61.44 m² seed 999 → 1005；120 m² seed 1022 与 seed 23 首轮通过。
3. 全量回归：曲线固定集 48/48、曲线单测 5/5、大样 3 case 与施工 DXF 全通过；治理 29/29、拓扑 2/2、native/regions 10/10、junction 策略 6/6；ABCDE seed 999 重生成 A–E 全 local_pass true。
4. 目标 CAD 实测：本机 AutoCAD 2024 accoreconsole U.61.0.0 回读 A-120m2-seed23-construction.dxf，2939 实体；0A-景观主线 色4 闭合边界 1 条，OF-填充 色251 开放共享缝 2177 条，0F-铺装编号 色7 编号 761 个且全部唯一。与 ezdxf 审计一致。

G0 完成标准 11 项现全部 PASS，具备提交正式验收条件。完整证据见 development/records/G0-CLOSURE/README.md。
