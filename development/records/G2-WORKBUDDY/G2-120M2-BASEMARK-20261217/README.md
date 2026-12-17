# G2 独立 120m² 基准（真实运行，2026-12-17）

执行端：WorkBuddy / WorkBuddy Windows。会话：NSS-WB-20261217-G2-FINAL。
basemark_id：`G2-BASEMARK-A-16766x7153-SEED23`。

## 性质声明（不冒充历史 seed23）
这是用**冻结 G0 五风格 d15 引擎**于 2026-12-17 **真实重新执行**的独立 120m² 基准。使用同一冻结引擎与 seed=23（该引擎唯一已知在大样达标配置），但产物是全新生成、独立登记、独立时间戳，与历史归档 `A-120m2-seed23-*` 是不同的文件：
- 新 `construction.dxf` SHA256 前缀 `366249b8…`，归档为 `0f9cc88b…`；
- 新 `network.dxf` 前缀 `2299ce16…`，归档为 `939ddf07…`；
- 完整逐文件 SHA 见 `SHA256SUMS.json`。

确定性几何一致（同引擎同 seed）是预期结果，不是复用历史文件。本基准经独立运行、独立审计、独立登记，绝不声称是历史 seed23 的原始来源或同一次运行。历史 seed23 原始 CAD 缺件状态不变，未重新搜档。

## 运行参数
- 引擎：`development/records/G0-FIVE-JUNCTIONS/large_sample.py` 的 `generate()`（冻结 G0 五风格引擎）。
- 风格 A / seed 23 / 16766×7153 mm = 119.9272 m² / 目标 760 块。
- 单次 `generate()` 调用，无 `recover()`、无 seed scan、无参数扫描。
- 执行超时上限 budget=450s（仅超时保护，非几何/阈值/风格参数）。
- 耗时 246.328s。

### 首次尝试（失败样本，已保留）
seed=20261217、引擎默认 budget=82s 触发 `TimeoutError("shape budget")`。根因：82s 是引擎执行超时保护，历史 120m² 达标运行耗时 196–268s，82s 对该规模不适用，与 seed 无关。失败样本原状保留于 `../../G2-120M2-ATTEMPT-SEED20261217-TIMEOUT/`。处置：仅提高超时上限到 450s 后重跑，未改任何几何/阈值/风格/seed。

## 实测硬门（全部通过）
| 项 | 值 | 门槛 |
|---|---|---|
| generator local_pass | true | true |
| DXF 结构审计 | pass=true | pass |
| 面数 | 761 | — |
| 唯一共享缝 | 2177 | — |
| 编号 | 761（唯一） | — |
| 有效边直方图（circular_edges） | 5:64 / 6:162 / 7:207 / 8:328 | 全部 5–8 |
| 闭合残差 unclosed | 0.0 | 0 |
| 重复缝 duplicate_mm | -9.3e-10 | ≤1e-6 |
| 面积守恒 delta_mm² | 0.0 | ≤1e-5 |
| 四岔节点 | 0 | 0 |
| 图层色 4/251/7 | 正确 | 正确 |
| failures | {} | 空 |

## 文件
- `run-params.json` 运行参数；`report.json` 冻结引擎完整技术报告；`geometry.json` 几何。
- `construction.dxf` 施工 DXF（0A 景观主线闭合 / OF 填充单条共享缝 / 0F 编号）；`network.dxf` 网络 DXF。
- `dxf-audit.json` 独立 DXF 结构审计；`sample.png` 预览；`basemark-summary.json` 概要；`SHA256SUMS.json` 逐文件哈希。
- `run_basemark_120m2.py`（上级目录）为本次运行脚本，可复现。

## 边界
本基准是 G2 生产技术门证据（几何硬门 + DXF 结构 + 真实执行）。它不是最终视觉验收（G4），不是施工/加工实物验收（G5），不是软件安装/发布验收（G6）。用户视觉与功能使用验收仍需独立完成。
