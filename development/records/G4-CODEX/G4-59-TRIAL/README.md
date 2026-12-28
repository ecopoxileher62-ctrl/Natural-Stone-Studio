# G4-59 Windows x64 试用包

Codex / Codex Desktop Windows / G4-59-TRIAL-20261228 / PR #103 #83 #85 #100 / codex/g4-visual-1224 / 基线 b2c7444be9ccc86090a7b1c555a7b6381c60a1b3

用户要求优先解决普通用户权限、启动异常和试用操作问题。此前 BAT 依赖安装目录写权限，VBS 未等待退出状态，工作台默认文档目录不可写时自动保存失败。现改为用户级日志和明确失败提示，文档不可用时改用用户数据目录。保留 VBS 和 BAT，使用 UTF-16 VBS 避免 Windows Script Host 中文编码错误。窗口显示版本，更新使用说明。未改引擎、施工质量门或 G5。

在 Windows 11 x64、Python 3.12.10 运行 application/build_windows_trial.py，使用匹配 G4-58 锁的独立环境。pack.py 按构建哈希清单压缩、CRC 检验并解压至带中文、空格及 & 的新目录。launch.py 实测 VBS、BAT、缺失运行目录和完整恢复，复核 8568 个文件。standard.py 和 ordinary.py 使用 Windows runas /trustlevel:0x20000 受限令牌，断言 IsUserAnAdmin 为 0。前者模拟文档目录不可用，默认保存与重新打开双区通过。后者运行实际 ZIP 解压副本，使用 G4-58 的直线及圆弧双区迁移项目。未创建另一个用户账户，非全新系统测试。

定向应用及多外环 60 项与 6 子测试通过。包内清单见 manifest.json.gz，ZIP 共 233532372 字节，SHA-256 f757f766ce3ac8568ea11f6fe945eaad7de9b81509fc957d8aba84cf3263c294。发布状态以远端复核记录为准。
2026-12-28T22:06:26.4203902+08:00 Codex / G4-59-TRIAL-20261228 · v0.3.5-trial 普通权限启动、安装目录免写日志、文档不可用备用保存与试用说明。60 项及 6 个子测试通过，非管理员解压副本局部生成、保存重开及 DXF 回读通过。待同步发布确认。

2026-12-28T22:08:07.0908578+08:00 Codex / Codex Desktop Windows / G4-59-RELEASE-20261228 · PR #103 #83 #85 #100 codex/g4-visual-1224 · [v0.3.5-trial 试用包](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/download/v0.3.5-trial/Natural-Stone-Studio-v0.3.5-trial-win64.zip) 已发布，标签 574e7cb55ba718fe2679de4633dd23540c6cbc68。233532372 字节，SHA-256 f757f766ce3ac8568ea11f6fe945eaad7de9b81509fc957d8aba84cf3263c294，匿名下载逐字节哈希一致。双区未选区哈希不变，71 块 164 缝，围合覆盖误差 0 mm²，仍有 24 处偏差、1 区面积分级未通过，仅供试用。下一步先核对 PR 头及用户实机反馈，性能和 G5 继续暂停。 Codex 单写至同步。
