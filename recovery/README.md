# 精确历史候选恢复区 — 不等于正式基线

原先只盘点项目目录漏掉了文件空间根目录；全局精确文件名搜索找到ZIP和wheel，2026-12-12按实际字节独立验证。此处保留一次性、小体量（合计约3.2MB）的完整包，保证GitHub接手不依赖另一端私有存储；不是重复历史归档集合。

- ZIP：NSS-0.8.6-dev-reference-routing-fix.zip，1826218字节，SHA256 c1eceddf83c66579d54ba569480834c3542652e19a7ae68ea16c31da8ff677c6。
- wheel：natural_stone_studio-0.8.6.dev0-py3-none-any.whl，1385121字节，SHA256 6b6748fbd28edf5f9fb272350eb8c68c0ae324ce7b8fbba00761105a193bb762。
- CRC通过；223/223源码清单匹配；64/64 wheel包文件与源码相同。ZIP共238条目，其中224个文件，223条清单加清单自身，不要混淆计数。
- 复现：python3 tools/verify_recovery.py；报告：0.8.6/VERIFICATION.json。

来源：原根目录两文件，来源会话包身份与仓库checkpoint预期哈希完全一致。对应持久文件ID记录于migration/SOURCE-RECOVERY-2026-12-12.md。

**候选只读。** 包内旧AGENTS/README/报告如有不同口径，只能作为历史证据，不覆盖仓库根的V2.0和当前规则；包中的取消功能、实验算法和参数也不自动继承。包内C/D命名图片不等于当前批准C/D原图，未匹配当前五图哈希的内置素材不得作为视觉基准。

下一任务：Issue #5核验P0实现/测试和模块复用矩阵，#6提交G0基线建议。源码可取得不等于G0、完整构建、视觉、加工或正式可用通过。不要在未批准时把候选代码直接变成主产品引擎。
