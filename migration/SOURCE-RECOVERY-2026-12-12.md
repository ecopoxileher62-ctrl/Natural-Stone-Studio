# 源码恢复证据（REPO-04）

执行者ChatGPT Work / Work / REPO-04-Work-20261212。全局精确文件名搜索发现两文件在根目录，修正此前“项目文件夹未找到”被扩大为“全部不可得”的结论；此前带日期报告保留为历史快照。

ZIP library_file_id：libfile_fde3_f-6fb9de0ab0948191a20f4ecbd84bc0fe_e7afbd074f50819193d4005ef7d25df8；file_id file_00000000d47c821180a2a99ec3854d10，版本0。
wheel library_file_id：libfile_fde3_f-be2b6d04e3048191bd56c859ef1c3e92_e7afbd074f50819193d4005ef7d25df8；file_id file_0000000087dc8211893c34bb504e66cb，版本1。

实际文件及SHA、字节、CRC、223/223清单和64/64 wheel源码结果见recovery/README.md、VERIFICATION.json及可复现核验工具。归档完整字节保留，无重包、重压缩或代码修订。

首次校验脚本使用size键遇KeyError，核实当前清单键为size_bytes后修正工具并完整重跑成功。尝试复跑5个候选参考路由/完整性测试文件时，环境缺pytest（No module named pytest），未执行；不能沿用报告中的67通过为本轮结果。仅恢复身份/材料一致性PASS，不代表P0功能复核或G0通过。
