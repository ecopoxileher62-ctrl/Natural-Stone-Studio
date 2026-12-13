# MIG-001 交接快照

Codex / Codex Desktop Windows / MIG-001-Codex-01a26cea · 2026-12-13（北京时间）。Issue #3，分支 `codex/mig-001-repository-inventory`，基线 `f389a34783d7d2fe065bdde06f4a8f9a015b4dcf`。候选及远端验证结果见该 Issue 的最终交接评论和关联 PR。

完成默认分支 Git 原字节索引、现用总纲及 ABCDE 身份核对、恢复原包核验、公开 Release 资产查询、历史原件缺口整理，以及 Windows 治理测试 UTF-8 修复。清单、复现和待取资产见 [MIG-001 报告](../../../migration/LIBRARY-INVENTORY-GAPS-2026-12-13.md)。SHA-256 与存储位置由报告登记。对应署名在 [MIG-001-Codex-01.json](../../updates/MIG-001-Codex-01.json)。

环境为 Windows NT 10.0.26100、Python 3.12.16、Git 2.56.0.windows.4。基线上 `python tools/session_start.py --json` 读取到相同默认分支 SHA、干净工作树和 G0。`python tools/verify_recovery.py` 通过 CRC、223/223 源码清单、64/64 wheel 源码文件一致性。索引脚本以 Git 对象原字节核验 100 个路径和 6,023,365 字节，命令单次超时 30 秒。五图及总纲锁与清单交叉核对 6/6；恢复包内退役 A/B 哈希与旧身份 2/2；公开 Release 接口 HTTP 200、无 Link、正文 `[]`。

第一次在默认 GBK 环境执行 `python -m unittest discover -s tests/governance -v`，29 项中 7 项报 `UnicodeDecodeError: 'gbk' codec can't decode byte ...`。受影响的是起步提示、入口链接、总纲修改、状态不一致、冻结锁篡改、路径越界、身份重标 7 个用例。来源是 `test_integrity.py` 与 `test_onboarding.py` 对 UTF-8 文件使用了默认文字编码，引入提交未定位。修复后按同一命令实跑 29/29，通过终端日志和 PR 检查复核。仓库资产盘点无产品几何运行、无 seed 或失败坐标；120 m²、产品功能及 G0 仍未放行。

本端无 Library 枚举工具。下一端先在 #3 确认写入范围，再用具备 Library 权限的端定点取 0.8.5 源包，接续项目文件夹的未完成分页，按缺口报告补精确原件。历史原件以实际可取的 SHA-256 供 #5 比对。完整 Library 应穷尽游标、逐项记录定位和原字节可取状态之后结案。没有需要从本机恢复的历史原件；本批写入权以 #3 最终交接评论为准。回滚由关联 PR 的 revert 完成。
