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
