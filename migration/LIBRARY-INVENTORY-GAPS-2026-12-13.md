# MIG-001 仓库盘点与历史原件缺口

Issue #3 · 基线 `f389a34783d7d2fe065bdde06f4a8f9a015b4dcf` · 2026-12-13（北京时间）

## 本次直接核验

- [Git 资产索引](GIT-ASSET-INVENTORY-f389a34.csv)覆盖该默认分支快照全部 100 个文件，共 6,023,365 字节，0 个 LFS 指针。每行包含来源提交、路径、Git blob、字节数和原字节 SHA-256。索引的 SHA-256 为 `66ea98285226d51506ff2c82105b9a0d271327b2c661f7a1d5b4a1e008b69cb9`。
- 当前 A-r2、B-r2、C、D、E 与 [原图清单](../references/originals/MANIFEST.json)匹配。原图来源见[身份登记](../references/ABCDE-ORIGINAL-IMAGE-REGISTER.md)。历史 A/B 原图可从 0.8.6 恢复包取得，限历史回归。
- [0.8.6 原源码 ZIP 与 wheel](../recovery/README.md)均可从 Git 取得。本次实跑匹配两个预期 SHA-256，CRC 检查通过，223/223 源码清单和 64/64 wheel 文件一致。Library 来源在[恢复记录](SOURCE-RECOVERY-2026-12-12.md)。精确原包无需重新寻找。
- 公开 Releases API 返回 HTTP 200、正文 `[]`、无分页链接。范围是固定基线的默认分支及公开 Releases。草稿 #25 继续由现有负责人维护，最新实验成果请从其分支读取。

## Library 侧缺口

完整 Library 盘点状态为 **NOT VERIFIED**。本端无可枚举该 Library 的连接器。已有[预盘点](LIBRARY-INVENTORY-PRELIMINARY-2026-12-12.md)只完成了前两页，各 200 条，后续游标仍未穷尽。下表原件在本次 `main` 快照及公开 Releases 中均未定位到；历史摘要仅引用原记录。

| 已知原件或批次 | 已有证据 | 接手动作 |
|---|---|---|
| 0.6.15 源码检查点、0.6.16 experimental ZIP、M9-07 Stage 4、production WIP、stock-fit patch | [首轮审计](BINARY-INTEGRITY-AUDIT-ROUND1-2026-12-12.md)留有字节数和 SHA-256，ZIP 有 CRC 结果 | 按文件名定位精确原件并匹配已知哈希，再供 #5 比对源码和 manifest |
| 0.6.16 experimental(1) ZIP、M9-07 Stage 3 | 预盘点有文件名和大小，首轮未取得字节 | 分别取得原件并验 SHA-256/CRC，确认两份 0.6.16 是否字节相同 |
| 0.6.15、0.6.18、0.6.59、0.8.2.dev0、0.8.3.dev0 等历史 wheel | [预盘点](LIBRARY-INVENTORY-PRELIMINARY-2026-12-12.md)有文件名和大小 | 若 0.6.15 wheel 已嵌入检查点，先比较哈希复用；其余核验 METADATA、RECORD 和包内容 |
| `NSS-0.8.5-dev-full-source.zip` 与对应 wheel | [#1 审计](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/issues/1)有源码哈希及 216 项 manifest 结果；`DEVELOPMENT-CHECKPOINT.md` 记录该 wheel 的 64/64 源码对应 | 精确文件名搜索；优先补 0.8.5→0.8.6 的源码对照，保留 wheel 原件 |
| `Natural-Stone-Studio-Codex-Handoff-20261208.zip` | 首轮已记录 279,512,487 字节、SHA-256、CRC 和 337 个 ZIP 条目 | 定位原件后按已有哈希校验；审查可发布范围，获准迁移的原件用同仓库 Release，登记版本、commit、大小和 SHA-256 |
| 历史 CDE ZIP、组合 ABCDE ZIP、两份 owner handoff 小包 | [交付索引](OWNER-HANDOFF-PACKAGE-INDEX-2026-12-12.md)有包名、大小、SHA-256；历史 ABCDE ZIP 内 A/B 已退役 | 保留原包来源链。当前视觉直接读仓库锁定的五张原图；历史包只作溯源 |
| 其余历史源包、补丁、参数、失败证据、CAD 预览、规格、交接记录和对话中的有效需求 | 早期分页尚未穷尽；类别和部分名称见预盘点 | 从最后可用游标继续，游标失效时从项目根重建分页；同时定点核对已知散落根目录的精确名称。记录路径、文件 ID、大小、版本、可取状态和哈希，按实际字节去重 |

有 Library 权限的端接手时，优先取得 0.8.5 源码、0.6.15/0.6.16 检查点、Stage 3/4 及 WIP/patch，供 #5 区分可复用模块和淘汰路线。确有发布权限或隐私限制的原件则登记缺口和可分享替代证据。完成分页、已知原件和缺件复核后再关闭 #3。

索引复现命令从仓库根执行，参数使用完整基线 SHA。若采用浅克隆，先取回该提交对象。

```text
python migration/index_git_assets.py f389a34783d7d2fe065bdde06f4a8f9a015b4dcf /path/to/inventory.csv
```
