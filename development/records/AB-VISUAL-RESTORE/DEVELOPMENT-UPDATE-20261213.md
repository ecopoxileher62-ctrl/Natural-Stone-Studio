# AB-RESTORE 交接更新｜2026-12-13｜ChatGPT / Chat
**任务：** Natural Stone Studio PR #43，历史 A/B 验收效果追溯。**执行人：** ChatGPT（聊天端）。**状态：** 部分恢复；不可声称完整入库/完整复现/施工通过。
**前序：** Codex `ab04ca1`；ChatGPT `0838621`、`3a879d6`。

## 本轮已经提交且远端读回
1. `FORENSIC-ORIGINAL-DELIVERY-20261213.md`：12月8日原文件时间与四宫格种子/快照的证据报告。
2. `irregular-original-selected-seeds.json`：四宫格原始选中种子 A-L 1024、B-L 1021、A-angled 1027、B-angled 1023，及共享缝数量、复绘状态。
3. `AB-VISUAL-RESTORE/README.md`：本次接续交接追加。
上述三项均在 PR #43 的 `codex/g0-pin-corners` 分支，**没有合并 main**。

## 尚未进入 GitHub 的内容——严禁误称已同步
独立的 `NSS-20261208-irregular-evidence-and-derived-CAD.zip` (6,696,613 bytes, SHA-256 `ab564e51ce416f104215c5c2908dbfc4ecfb8c0a6445693df0c6190ec7518d4c`) **仍为聊天工件文件，不在 GitHub**。包含四组来自原始历史 ZIP 的 NPZ、JSON、PNG 及派生 DXF。原始资料源于项目资料库：
`/碎拼软件开发/06_历史版本归档/阶段实验包_待核验/stone-visual-baseline-and-irregular.zip`
(4,139,482 bytes; SHA-256 `8e435b7ba5f056f2da994a7d1c1d0b8056136b08f42253645e4e06fd2d74130a`)。
归档仍留资料库，不应在公开 GitHub 上传未经检查的其他私人/无关文件。
**后续接手端任务：** 从该精确 Library 路径读取原包，依本目录 `FORENSIC-ORIGINAL-DELIVERY-20261213.md` 恢复四 NPZ/JSON/PNG 并按指定 SHA 确认，再按仓库公开内容合规清单将所需资产放入 PR #43；不要把派生 DXF 误标为历史原 CAD。

## 精确取证与验收边界
原始四宫格 NPZ 无随机数绘图复现四单图，逐图像素差 0；但是 A-balanced.png/B-balanced.png 仍缺原始 winning seed、当时完整日志、原始 CAD/共享缝坐标，尚未精确复现。旧图已验收无需用户复验。禁止盲试种子和默认重跑。全套施工硬门以及正式 120㎡ 均未执行，必须按次序推进。

## 交接纪律
所有端读最新 PR #43 和本日志，接手先确认远端 HEAD、冲突与归档哈希；每次开发提交独立可复验结果、更新日志、开发者署名。二进制与长日志没有真正 GitHub 提交前必须持续标注“未同步”，不得使用“全部完成”口径。

## 补充执行：2026-12-13｜ChatGPT / Chat｜AB-FORENSIC-INTEGRITY-02
1. 本地逐字节复核 `NSS-20261208-irregular-evidence-and-derived-CAD.zip`：6,696,613 bytes，SHA256 `ab564e51ce416f104215c5c2908dbfc4ecfb8c0a6445693df0c6190ec7518d4c`；ZIP CRC 零错误，36 项成员。四个原 JSON 的选中种子、候选列表、板块数、共享缝数、NPZ/P​​NG 哈希及派生 DXF 哈希一致，8 种核验项每案全部通过。
2. 新增无需 NumPy、无随机生成行为的独立工具 [verify_irregular_evidence.py](verify_irregular_evidence.py)，输入为上述 ZIP，输出 JSON 和明确的 `PASS_EVIDENCE_INTEGRITY_ONLY`，失败返回退出码 1。原型在本地同一资料包复核通过；**仅历史证据完整性**。
3. 用 ezdxf 1.4.4 读取四份真实派生 DXF：每案 1 根闭合 `0A-景观主线` 外边界 PL，独立未闭合 `OF-填充` 分缝 PL 分别 356 / 304 / 347 / 285 根；`0F-铺装编号` 图层存在但无编号实体。三个图层颜色分别 4 / 251 / 7。证据见 [derived-dxf-structure-20261213.json](derived-dxf-structure-20261213.json)。这不代表闭合填充区、切割与编号等施工硬门已经通过。
4. GitHub 同步状态：工具、两份追溯报告、种子清单、交接日志、DXF只读审计均已提交至 PR #43；**6.7MB 的二进制交付 ZIP 仍未提交 GitHub**，不可宣称“全部入库”。原始包在 Library 的确切位置见上文。
5. 原始矩形 A-balanced/B-balanced 的 winning seed、运行命令、原始 CAD 仍未找回，故没有执行默认生成、施工硬门修复或新的正式 120㎡ 测试。用户认可的历史视觉保持冻结。

## 补充执行：2026-12-13｜ChatGPT / Chat｜AB-BALANCED-PROVENANCE-03
- 提交 [replay_irregular_original.py](replay_irregular_original.py)，可移植、无种子搜索，使用资料库原始 `stone-visual-baseline-and-irregular.zip` 内存储的四组 NPZ 及同批源码复绘，并可选导出明确标记“派生”的 DXF。禁止误称历史 CAD。
- 对 12月8日同一分钟的 `balanced_stone_review.py` / `balanced_stone_geometry.py` 原始字节开展 AST 和实际写出函数复核，结果见 [BALANCED-ORIGINAL-IO-FORENSICS.md](BALANCED-ORIGINAL-IO-FORENSICS.md)。两份脚本明确只保存 PNG；review 仅向终端打印统计，无任何内置 DXF/NPZ/JSON 几何输出。**原 CAD 是否曾被其他程序生成尚无证据**，不能假设原 CAD 原本存在。
- 审计本地八份历史档案，均未找到三张锁定 PNG 的 SHA256 完整字节副本；这仅是八份档案的排除结果，不代表其他资料库与原会话也不存在。
- 当前 PR #43 新增源码、审计说明，矩形真实 winning seeds、完整 stdout 和任何原 CAD/快照仍未找回；6.7MB 原始几何交付 ZIP 仍未上传 GitHub。这些缺口维持开放，不启动正式120㎡。

## 2026-12-13｜ChatGPT / Chat｜AB-HISTORICAL-AUDIT-04
- 进一步检索历史会话和当前项目 Library。已确证 `A-balanced.png`/ `B-balanced.png` 与各自两份 balanced 历史脚本同一分钟进入资料库，但无原会话参数、`--trials`、winning seed 或当年另存 CAD 的直接记录。此前同批源码没有保留 seed、NPZ、DXF、JSON 的写出逻辑，故“原 CAD 必然存在”不能作为搜寻前提。原始 PNG 内没有 Pillow info 元信息可恢复参数。本轮**未进行候选种子试跑**。
- [新增历史几何只读审计源码](audit_frozen_irregular.py)及 [原始历史审计结果 JSON](original-irregular-historical-audit.json)。执行方式：
  `python development/records/AB-VISUAL-RESTORE/audit_frozen_irregular.py /资料空间/stone-visual-baseline-and-irregular.zip --output audit.json`。实际以资料库 ZIP 本地执行成功，读取原始 NPZ/JSON、原版审核函数；不重新生成石材。历史自检 A-L、B-L、A-angled、B-angled 的石材分别 120/109/117/97，四岔及共缝归属错误全部 0；少于5边的筛查数量分别 0/4/3/1，角度或长宽比筛查异常分别 4/6/9/3。这些是**历史检查程序的筛查，不是总纲施工门通过证明**。历史样本虽报告约120㎡，不能冒充本轮正式120㎡测试。
- 下一步真实阻塞：A/B矩形原生成会话参数（winning seed、原日志、如有原几何文件）仍未找到；6.7MB二进制交付包仍未同步 GitHub；本轮提交的审计脚本和 JSON 已可由 Codex 在仓库读取。不要按默认种子重跑，不让用户重验旧图。

## 2026-12-13｜ChatGPT / Chat｜AB-FROZEN-RECT-05（后续冻结样板精确恢复）
- 从 Project Library 原始 `stone-visual-baseline-and-irregular.zip` 的 README 原文确认：**2026年12月8日用户视觉确认的是冻结矩形 `frozen/A-contact-fit.png` 与 `frozen/B-staggered.png`，二者有冻结的原始共享缝 NPZ 快照**。其身份/源码阶段不得与更早的 `A-balanced.png`/`B-balanced.png` 混为一谈，三张目前锁定的效果文件也不得删除。此前一直追查早期 balanced 的未知 winning seeds，不应阻止已冻结几何的施工技术开发。
- 真实执行**无随机数原快照复绘**，`A-seams.npz` 351 根共享缝，`B-seams.npz` 294 根；使用同包 `adjust_seam_amplitude.render`，相对各自冻结 PNG 像素差 **0 / 0**。
- README 实存参数：A seed 1022、内投点101、形态拟合权重0.5；B seed 1020、内投点80、形态拟合权重1.0，另有三处错缝后处理；roughness 0.68、gain 1、单参考、12000×10000mm、默认接缝0mm。该参数属于**后续冻结版**，禁止移植到早期 balanced 文件。
- 原 NPZ SHA-256：A `e61d81f0cb3b806e8f3189d9f69ea0ec8d67d1152e5445af3d12b521fa12e7d6`；B `3b5bc6d800b6e43b66677416c5249cbcb39ebef17e8fc2c1278a4b6d1038f78e`。
- 新派生 DXF：A SHA256 `3db63027b450545930a87780885ce01fb333feb2f1baa4e9ac5e8c482d6bccdd`；B `93ce1ea9cf4c18269ac6de8ecfc46297a72f07ad339b80666a6608a96542da18`。**仅用于保留冻结原几何，非原历史 CAD，不代表已经通过编号、施工图或任意边界生成等技术硬门。**
- 已提交 [无随机复绘及派生DXF源码](replay_frozen_rectangular.py)和 [准确哈希/参数/验收边界清单](frozen-rectangular-original-replay.json)。脚本以本地原包运行并获取上述零像素差结果；仓库源码可在其他端按原包复核。仓库中尚未纳入原始二进制 NPZ、派生 DXF 及6.7MB异形交付包，**仍非完全同步**。
- 下一技术动作优先在冻结 NPZ 基础上做共享边拓扑 / 有效边 / 原料 1200×600 / 节点/长直通缝/闭合覆盖的只读全图诊断；任何修复只能限定共享缝局部、留有图像回归检查，不得损害已冻结视觉。正式新 120㎡ 及软件完整施工功能验收在 A/B 完整技术放行后执行。

## 2026-12-13｜ChatGPT / Chat｜AB-FROZEN-RECT-STOCK-06
**突破历史取证等待、转入原冻结样板的只读施工可行性验证。**
- 项目 Library 的原始 `stone-visual-baseline-and-irregular.zip` 明确载明后来用户视觉确认的冻结矩形样板是 `A-contact-fit.png` / `B-staggered.png`（原始 NPZ 同包），而早期 `A-balanced.png` / `B-balanced.png` 是不同的历史节点。三张目前登记为用户认可的图仍保持锁定，不覆盖。
- 真实执行原 NPZ + 同包原始绘制函数，两张冻结图逐像素复绘差异都是 **0**；A 351 条原共享缝，B 294 条。脚本与结果已入库：[replay_frozen_rectangular.py](replay_frozen_rectangular.py)、[frozen-rectangular-original-replay.json](frozen-rectangular-original-replay.json)。新 DXF 是由这些快照派生，**不是历史原 CAD**。
- 只读检查冻结版各石材真实闭合面，按 `1200×600 mm` 原料、旋转每隔0.5°的外接矩形筛查：A 120块，76块**面积本身**超过720,000mm²，约119块在采样角度下不满足；B 103块，90块面积超限，采样不合格103块。严格可证明：若现有共享缝保持原样且每块新板面积 ≤0.72m²，A总块数至少221（比冻结原版多101），B至少225（比原版多122）。这是面积下界，不以近似旋转筛查替代正式切割器，亦不等于必须新增的具体分缝条数。
- 量测脚本 [audit_frozen_rectangular_stock.py](audit_frozen_rectangular_stock.py)；摘要 [frozen-rectangular-stock-preliminary.json](frozen-rectangular-stock-preliminary.json)。原始归档 `rectangular-audit.json` 自带的历史筛查：A边数不足5有2块、B有1块，角度或长宽比异常 A4、B1；四岔与共缝归属原历史报告为0。历史口径不能冒充总纲正式边数和施工验收。
- 方案门：**保留全部原始冻结接缝为视觉不可变基线**，增量分缝属于单独的施工层/可追踪派生方案，必须量测其对可见整体线性、块形、密度的变化；如硬门不可能兼顾原样，明确列出可行取舍，不擅自宣布已达成。先做共享缝拓扑/精确旋转卡尺/三岔和分缝策略的全局约束求解，而非逐块随意修补。
- 二进制 NPZ/派生 DXF 与6.7MB历史交付包尚未进入 GitHub；代码、参数、哈希、统计和开发日志已进入 PR #43。正式全套 A/B 技术验收及新 120m² 样板未放行。

## 2026-12-13｜ChatGPT / Chat｜STOCK-CONTINUOUS-07
**本轮成果属于可复用几何算法与只读施工诊断，尚非生成器集成或施工图放行。**
1. 现场在原始 `stone-visual-baseline-and-irregular.zip` 的冻结共享缝 NPZ 上重建 A 120、B 103 个区域；面积分别为 119999999.999996 / 120000000.000003 mm²，原 ZIP CRC 通过。**未生成任何新砖形、未改一根原缝。**
2. 已实现 [stock_fit_continuous.py](stock_fit_continuous.py)：将任意多边形的凸包置入 1200×600 mm 矩形，连续优化旋转角度；枚举凸包支撑点切换角、局部宽/高极值和两条尺寸超限函数交点，不再0.5°抽样。求解是浮点数值精确（容差 1e-7 mm），不是符号/区间证明。
3. [test_stock_fit_continuous.py](test_stock_fit_continuous.py) 六项测试已在本地实际运行 **6/6通过**：各种旋转的精准贴边矩形、超长/超宽拒绝、较小矩形、非凸几何、无效输入及近边界精度。新增 [CI](../../../.github/workflows/frozen-stock-fit.yml)（实际仓库路径为 `.github/workflows/frozen-stock-fit.yml`），只在相关文件变化或手动触发时运行；CI 云端实际运行状态待 GitHub Actions 返回，不可等同于本地通过。
4. [verify_frozen_stock_continuous.py](verify_frozen_stock_continuous.py) 对原始冻结几何真实执行完毕。**A符合 1 / 不符合119 / 面积超限76；B符合0 / 不符合103 / 面积超限90**。验证摘要和算法状态见 [frozen-continuous-stock-audit-20261213.json](frozen-continuous-stock-audit-20261213.json)。历史A/B各120㎡不等同于新运行的正式120㎡施工验收。
5. 施工路线：维持所有原始冻结共享缝及A/B历史视觉基线作为只读源；把新增切割缝设计成单独增量派生方案，逐次检查相邻面闭合、三岔/四岔、5–8真实边、切割矩形、最小有效宽度及对原图的视觉偏离。没有证明完全无视觉变化的增缝方案必定存在，故不得对用户许诺零视觉变化或擅自覆盖原版。
6. GitHub：上述源码、测试、CI配置、JSON报告和本日志已经提交 PR #43；**二进制NPZ/DXF和6.7MB证据ZIP仍未上传**。本次没有把历史原图替换为自己绘制的图。后续优先联通软件主引擎切割约束接口，建立基于冻结拓扑的约束求解；不能仅停留在检测器。

## 2026-12-13｜ChatGPT / Chat｜AB-BINARY-AND-EXPORT-GATE-08
- 为解决长期二进制未同步问题，把 Project Library 原字节历史 ZIP（4,139,482bytes）拆为15个 Git binary blob，按照各块 Git对象SHA-1 校验，加入 PR #43 的 `original_archive_parts/`，并附 `original_archive_parts.manifest.json` 和 `rebuild_original_archive.py`。原版冻结 A/B 及异形四宫格 NPZ、图片、JSON和绘制源码现有确定性仓库恢复路径；更早的 `A-balanced/B-balanced` winning seed 仍缺。仓库保存原 ZIP，不代表派生DXF已作为文件上传。
- 新增可供主程序调用的 `stock_export_gate.py`：要求GeoJSON明确毫米单位，对最终石材逐件连续角度计算1200×600 mm原料装入是否可能，失败不可冒充施工通过；强制拒绝无效、未闭合、重复编号、多孔几何。工程入口及9项新单测与原6项共计15/15本地通过。`0.8.6` 产品内部尚未接线，因当前项目源码包不是可直接编辑目录，不允许谎称已经实现软件导出阻断。CI 工作流已经覆盖新测试。
- GitHub原始文件重组的原字节SHA-256、逐份Git blob哈希与ZIP CRC均写入清单和重组程序；可在另一端按命令自行验证。所有新路径通过正式开发署名JSON登记。不覆盖旧效果或原项目基线。

## 2026-12-13｜ChatGPT / Chat｜AB-DXF-REAL-EXPORT-09
- 新增实际 DXF 输出前技术质量门 [dxf_output_gate.py](dxf_output_gate.py) 与 [9项隔离回归测试](test_dxf_output_gate.py)。检查 DXF `$INSUNITS=4`、指定图层/颜色、外边界闭合PL、内部共享缝独立开放PL、原线网重新 polygonize 的闭合区域/面积覆盖、部分拓扑四岔节点、分缝对象重复、石材编号实体数量与连续旋转1200×600外接矩形。遇到错误退出码1/2，禁止把此检测器输出解释成完整施工放行。
- 对冻结 A/B 原派生 DXF **真实读取**，A原351根共享缝，面重建只有78（历史原始NPZ记录120块）；B原294根缝，面重建只有75（原始103块）。polygonize未发现外轮廓覆盖缺失，但原缝网无法形成全部独立面，不能人工误认为已闭合分石材。noded端点度数≥4数量A21/B19，这只是初步拓扑嫌疑，不是总纲完整节点终审。按照已重建面检查，切割不合格A77/B75；两版均缺石材编号。其余原面切割不合格119/103由先前独立连续验算确定，**两种计数分母不同，不应混淆**。
- 数据：[A实际CAD结果](frozen-A-dxf-gate.json) 与 [B实际CAD结果](frozen-B-dxf-gate.json)。已在本地执行并产生失败返回码1，不修改原版几何，也没有重新绘制视觉意向图。
- 新增 [冻结原NPZ→DXF→质量门端到端回归](test_archived_dxf_e2e.py)，A/B两种真实归档样例本地2/2通过，预期结果是**正确拒绝不合格旧CAD**。DXF隔离测试本地9/9、此前连续角度与GeoJSON接口测试15/15，合计26项。CI已接入 `.github/workflows/frozen-stock-fit.yml`，先从Git二进制分卷恢复原始ZIP再运行全部测试；此批CI独立结果以GitHub Actions实际状态为准。
- 关键限制：此模块是完整输出**外置前置验收接口**，不是0.8.6 wheel的内置拦截。仍未完成有效边5–8、最小有效宽度、编号规则、真正共缝唯一所有权、全部CAD工作流及视觉对照的全套施工验收。主引擎还需显式接线与带成功样本的出图检验。冻结旧效果不需用户重复验收。正式新120㎡未开始。
