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
