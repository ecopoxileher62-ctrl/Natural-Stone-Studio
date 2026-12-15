# 用户已确认的 A/B 铺装输出基线

Codex / Codex Desktop Windows / AB-RESTORE-01a26cea。关联 Issue #6、#3、draft PR #43，分支 codex/g0-pin-corners，起点 90c8de3fe01fa557c027529170a0b4984dfef50a。

用户明确停用 PR #43 反复运行的通用生成路线。三张原始 PNG 来自用户交付的 AB_visual_images.zip，原样锁为已验收的输出基线，不要求重复验收。仓库登记的意向原图仍用于输入。文件哈希、大小、来源以及复现结果见 [manifest.json](manifest.json)。

已核对恢复包 0.8.6 中 visual_baseline/detail_stone_review.py。该历史脚本输出尺寸、边距和两种风格均与验收材料特征吻合，是待确认候选。按默认设置真实执行了 A/B 各一轮，每轮 12 个原脚本候选、120 秒上限，未做额外参数搜索。Python 3.12、已有 NumPy/Pillow/Shapely 与隔离安装的免费 SciPy 1.15.3。命令在已核验解压根且 PATH/PYTHONPATH 可导入同包的环境执行：

    python -m natural_stone_studio.visual_baseline.detail_stone_review --style A --output A-replay.png
    python -m natural_stone_studio.visual_baseline.detail_stone_review --style B --output B-replay.png

两次均完成。与同尺寸验收 PNG 比较，A 有 295,003 个灰度像素不同，B 有 273,991 个。验收图在三个灰度阈值下的连通区域计数稳定为 A 114 块、B 102 块，同目录 120sqm-stones.geojson 有 199 个面，实测 120 m²，不对应验收布局。回放是历史入口排查证据。

精确源码版本、原生成参数、对应原生 CAD 和同版几何仍未找到。旧 Library 清单里的开发检查点仍是线索；本端没有已验证的 Library 枚举入口。下一动作是由能读取历史项目 Library 的接续端定点找同名 A/B 输出和相邻的 CAD、参数、源包或运行日志，以 SHA-256 或同一排布几何对证。精确复现后，才在这条原版路径修施工硬门。完整技术检查和正式 120 m² 仍未启动。

## 用户补交历史源码包

[原包](NSS-AB-historical-source.zip)含四份历史脚本、三张确认图、两张默认回放图及一份日志。[逐项指纹](historical-source.json)记录 CRC 校验、原包与成员 SHA-256。三张确认图全部与锁定文件逐字节相同。本包确立了同批历史源码的来源。A/B 平衡脚本的默认配置是种子 999–1010，A/B 目标数分别为 101/80，矩形 12000 × 10000 mm；这些是脚本默认值，未确认是验收图实际参数。

包内两张 1830 × 1530 默认回放与确认图分别有 294,771 和 272,050 像素不同，与本仓库此前在 0.8.6 上跑出的两张图也分别不同。日志实存仅一行 A 结果，未提供 B 的完整运行记录、选中种子、精确依赖版本、四宫格合成脚本或原 CAD。项目 Space 根页索引以三个图名查无匹配，范围限该根页。没有重复运行默认回放，没有试种子。接续先查本包生成时所在的历史交付目录或会话，找当时真实调用、选中候选及 CAD；找到可核验参数再做固定运行。保留确认图及施工门。

## 2026-12-08 大型交接包取证

使用目录中的连续分卷恢复了 279,512,487 字节的原始 ZIP，14/14 分卷尺寸和 SHA-256、整包 SHA-256 和 337 项 ZIP CRC 全部通过。输入目录未修改。双重验证的原包 SHA-256 为 `5bfc5a6512542238fbe356b0ebf293cc8803e05e3d44deb2210170b3e0628c2c`。原包重新取得方式为使用用户交付分卷与 [原清单](NSS-Handoff-manifest.json) 执行 `python recover_handoff.py <分卷目录> <新取证目录>`。279 MB 原包及完整解包含原始沟通、用户素材和文档，本批未上传至公开仓库，Git 中存有取证脚本、校验及结论。

[递归检索](handoff-provenance.json)检查了 43 个容器、2,460 个文件成员（含 ZIP、wheel、DOCX 内部），按已锁三图与历史脚本的 SHA-256、精确文件名及可索引文本查找。没有匹配三图、四份已知脚本或 A-contact-fit/B-staggered 的命名。原包 START-HERE 标示截至 2026-12-08 的 0.6.4 加补丁快照。其 docs/成果与复现索引.md 记录 STYLE_DENSE/STYLE_LARGE 共享分缝样板使用种子 20261209，分别 404/325 板，且原记录视觉不通过。这两份 CAD 对应更早的试验。仓库已确认 A-balanced/B-balanced 为 114/102 板；不能把上述命令、seed 或 DXF 用于复现这批图。交接包记录限历史排除与技术沿革。

后续按三张确认图与 NSS-AB-historical-source.zip 的指纹追查 12 月 8 日之后的实际输出目录和日志。精确参数、获胜 seed、环境、原 CAD 和四图合成仍缺。未执行生成或新 120 m² 试验。

## 跨端获取

从 PR #43 检出本目录即可接续，无需读取其他开发端的本地目录。

| 所需材料 | 仓库文件 |
| --- | --- |
| 已验收的 A/B 效果与异形边界图 | [A](A-balanced.png) · [B](B-balanced.png) · [异形边界](stone-irregular-review.png) · [基线指纹](manifest.json) |
| 已获得的平衡版历史脚本、原图、回放样例和日志 | [NSS-AB-historical-source.zip](NSS-AB-historical-source.zip) · [取证清单](historical-source.json) |
| 12 月 8 日早期 A/B 源码、两个场地边界、两套 DXF、预设、预览、完整报告与现存日志 | [59 项协同取证 ZIP](handoff-20261208-ab-evidence.zip) · [归档 SHA-256、逐项指纹及原包 337 项索引](handoff-20261208-ab-evidence.json) |
| 早期包恢复过程与嵌套档案检索 | [恢复脚本](recover_handoff.py) · [检索脚本](inspect_handoff.py) · [检索结果](handoff-provenance.json) |

协同包 5,189,492 字节，SHA-256 `2654f71a727aaa08716f8606c969a2104133e6dd04489b2c7b75c40bb127fd0d`。59 项内容逐字节取自已验证原包。原包其余内容有历史沟通、其他版本和非本任务素材，在这里提供成员索引作为溯源。早期 CAD 和运行资料只对应 404/325 板的早期试验。未找到的 114/102 板确认版实际运行参数、选中种子和原 CAD 仍须从后续交付找回；任何端均可用本目录指纹核对新材料，无须借用本机。未执行生成。

## 原 CAD 候选筛查

[只读筛查脚本](check_historical_cad.py)从 DXF 读取实际闭合区。先按 0.8.6 施工包读回试验，旧文件使用 `0F-填充` 图层，脚本随即使用旧图层直接重新闭合统计。无需启动生成或修改 CAD。在已验证恢复源码与 ezdxf、Shapely 环境执行 `python check_historical_cad.py A <候选.dxf>`，B 同理。相同块数仅作为候选预筛，仍需对照缝网几何。

[读回证据](historical-cad-count.jsonl)证明仓库协同 ZIP 内两份 DXF 各为 120 m²，分别闭合 404、325 个区域，排除为 114、102 块的两份确认图。两次现代施工包读取因旧填充图层不符退出，已记录为格式差异。实际 DXF 无修改。

本地项目后续交付目录、接手记录、项目 Space 可读页面、GitHub 工单按精确图名检查，未定位到验收原始生成会话。项目 Library 已列出较晚的 0.6.15/0.6.16 检查点及 0.6.59、0.8.2/0.8.3 wheel，当前可见的是档案清单，未取得这些包。下一优先取实际 12 月 8 日之后的生成目录、回复附件及原 CAD；版本包是旁证。找到可读原件后先用锁图哈希和 CAD 确认是否同版，再核验参数与种子。无额外生成。

## 已提供源码的版本边界

[源码谱系对照](source-lineage.json)直接从仓库的两个原 ZIP 取指纹。0.8.6 恢复包内 25 份版本清单没有匹配四个补交脚本的 SHA-256。0.8.6 内两份同名 detail 脚本即使统一换行，源码与语法树也不同，生成和复核逻辑发生了实质变更。0.8.6 A/B 专用入口内置的 A 1022、B 1020 不能据此归给已确认的 balanced 图。此处仅排除已查版本，无法由清单反推实际参数。

仓库远端分支和本地交付目录本轮无新增历史后续原件。现阶段直接可核验的最高优先级输入为 12 月 8 日之后的同批交付 ZIP、运行日志或原 CAD。唯一有效复现前提是取得能与锁定图或同批 CAD 对证的历史调用。未运行生成。

## 2026-12-13 ChatGPT 原始异形证据恢复及交接状态

已从 Project Library 同批历史归档恢复异形四宫格的四份原始共享缝 NPZ、原始 JSON 选中种子、独立 PNG 和生成代码；原始几何复绘四单图均像素差 0。种子依次为 A-L 1024、B-L 1021、A-angled 1027、B-angled 1023。参见 [原始种子结构化清单](irregular-original-selected-seeds.json) 和 [技术取证报告](FORENSIC-ORIGINAL-DELIVERY-20261213.md)。

**同步范围特别声明：** 以上两份取证文字已提交 PR #43，但 6,696,613 字节的 `NSS-20261208-irregular-evidence-and-derived-CAD.zip`（原始 NPZ/PNG/JSON + 新导出 DXF）**尚未上传 GitHub**，原包只在资料库及聊天交付工件中。派生 DXF 不得标成历史原 CAD。不能称全部成果已入库。详见 [本轮正式交接日志](DEVELOPMENT-UPDATE-20261213.md)，其中明确原始资料空间目录、SHA-256、缺项与下一步。

两张矩形 A-balanced/B-balanced 实际获胜种子、完整原始运行日志和原 CAD 仍缺，不允许把异形四宫格种子移植过去。未运行新生成、施工硬门或正式 120㎡；已验收视觉无需用户重复验收。

## 2026-12-13 ChatGPT｜原始二进制资料进仓及施工接口

已从项目 Library 精确原字节取得 `stone-visual-baseline-and-irregular.zip`（4,139,482字节，SHA-256 `8e435b7ba5f056f2da994a7d1c1d0b8056136b08f42253645e4e06fd2d74130a`），**以15个Git原始二进制分卷**保存在 [original_archive_parts/](original_archive_parts/)，同时保存 [逐卷哈希清单](original_archive_parts.manifest.json) 与 [安全重组工具](rebuild_original_archive.py)。这是 GitHub 真正持有的原始资料字节，而非仅列出Library路径。每卷按 Git blob SHA-1 预先核验；重组器会再次核验各卷、整包 SHA-256、ZIP CRC。不能将晚期冻结 A/B（`A-contact-fit/B-staggered`）与早期 `A-balanced/B-balanced` 文件混为同版。

恢复命令：

```bash
python development/records/AB-VISUAL-RESTORE/rebuild_original_archive.py \
  development/records/AB-VISUAL-RESTORE/original_archive_parts \
  --output /tmp/stone-visual-baseline-and-irregular.zip
```

新增 [stock_export_gate.py](stock_export_gate.py) / [test_stock_export_gate.py](test_stock_export_gate.py)：接收输出前的毫米制 GeoJSON `FeatureCollection` 石材面（根节点需明确 `"units":"mm"`，每面 `properties.piece_id`），基于已有连续旋转求解判断每块能否放入 `1200×600 mm`，拒绝未知单位、重号、未闭合面、无效面及带孔面。命令：

```bash
python development/records/AB-VISUAL-RESTORE/stock_export_gate.py final-stones.geojson \
  --report stock-gate-result.json
```

成功返回0，不满足切割返回1，输入无效返回2；JSON注明 `full_construction_approved:false`。**此为主软件可调用的工程接口，并不等于已经修改0.8.6 wheel内的产品导出流程。** 下一步应在主软件完成铺装、施工DXF输出前调用此门，并合并共享缝拓扑、边数、节点、最小宽度等全部验收。15项本地回归测试通过；远端 CI 需独立确认。本轮未增加任何新施工缝，也未重绘原冻结图。

取证边界：早期 A-balanced/B-balanced 的 winning seeds 和完整运行日志仍未恢复；原版源码只保存 PNG，不能假定存在原CAD。资料包包含后来冻结版和四宫格的原始NPZ，可用于无生成复绘和派生DXF。旧效果不要求用户复验。正式新120㎡试验及完整技术验收均未放行。

## 2026-12-13 真实 DXF 出图质量门
新 [DXF预检接口](dxf_output_gate.py)、[独立测试](test_dxf_output_gate.py)、[源NPZ端到端回归](test_archived_dxf_e2e.py) 及 [A/B实际失败数据](frozen-A-dxf-gate.json) / [B](frozen-B-dxf-gate.json) 已进入 PR #43。

使用：`python development/records/AB-VISUAL-RESTORE/dxf_output_gate.py source.dxf --expected-faces N --report result.json`。输入须毫米 DXF，原轮廓层 `0A-景观主线` 色4，单根共缝 `OF-填充` 色251，编号 `0F-铺装编号` 色7。输出检查的是**真实DXF实体**，不是Raster。样板A经复核仅78个可由线网重新 polygonize 的面（原数据120），B仅75个（原103），并有节点、尺寸、编号缺陷。若检测器通过也**不等于完整施工放行**，后续需有效边、颈宽、共缝唯一性及全部施工/使用功能验收。

此脚本目前为外置可调用质量门，尚未接入0.8.6 wheel产品内部导出按钮，不能宣布正式软件已可阻断导出。

最新施工诊断见 [冻结版闭合与编号](FROZEN-CLOSURE-AND-NUMBERING.md)。A/B 已在原缝派生 CAD 恢复完整闭合、双归属、逐块编号且复绘零像素差；原料和有效边硬门仍失败。

[冻结版原料分切小样](FROZEN-MACHINING-PROBE.md)已实测 A/B 四块固定编号板。三块全部通过局部几何和装箱门，A P05 宽度／长宽比仍失败。原缝与试验加工缝分别存放。

[最新 P05 修复与相邻加工缝校验](FROZEN-ADJACENT-CUTS.md)已修复 P05 条片，保留旧三组分切。A/B 两组相邻小样读回闭合编号 12/10 件。B 四件环起点计数与新增缝观感尚有问题，未放行整图。

[最新环起点修复与加工缝缓弯](FROZEN-RING-CURVES.md)保留原方案。31 件新计数稳定，A/B 固定邻区已叠加复核。A 仍有直贯缝，整图与视觉未放行。

[A P09 五件分区与实际 CAD](P09-FIVE-PIECES.md)替代局部六件方案，最长近直段从 781 降至 541 mm，保留 P05 与冻结共缝。R05 短向总余量 2.36 mm，加工损耗及整图门未放行。

[P09 余量复核与离线试算](P09-LOSS.md)保留五件和 P05。新 R05 每侧可扣约 16 mm，示例损耗下 P05-02 超限。工厂参数和完整 A/B 仍待核实。

[P09 完整邻区与分离三岔预算](P09-OFFSET.md)视觉拒绝，保留失败对照，不进入正式样板。

[P09 错位咬合小样](P09-BRIDGE.md)已生成，等待用户视觉确认后再推进。

[当前 A 整片生成小样](A-FIELD.md)上批 P09 视觉被否决，三张独立生成小样待确认，未放行施工。

[A-field-1.0 已锁定](A-FIELD-LOCK.md)用户确认前三张接近意向。五张可回放，保留原三张，级配与施工未放行。
