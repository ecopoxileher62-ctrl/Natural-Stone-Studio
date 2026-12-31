2026-12-31T21:45:41.0341219+08:00 Codex · Codex Desktop Windows · G4-91-TRIAL-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · 基线 fe2a78d。首包启动复核出现 pyc 改写，构建校验、排板与编辑子进程统一 -B。新包 6016 文件校验通过，ZIP 216738192 字节，SHA-256 c17cb48266e17b864990f1cc18406b181750fa4d332dfd498610d0a2476d1aa9。待完成桌面复测及发行。 Codex 单写，提交为本条所在提交。

# v0.3.10-trial 发行记录

- [发布页](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/tag/v0.3.10-trial) 和 [Windows 64 位 ZIP](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/download/v0.3.10-trial/Natural-Stone-Studio-v0.3.10-trial-win64.zip)。标签对应 1ad8b5cbffa3db6b9fb0689c454857e363bd14a9。216738192 字节，SHA-256 c17cb48266e17b864990f1cc18406b181750fa4d332dfd498610d0a2476d1aa9。draft.log、publish.log、download.log 记录上传校验及公开完整下载。旧版未覆盖。
- 本目录根的构建及测试日志为首包诊断。launch.log 发现校验时 Python 字节码缓存被重写，首包不发。正式包证据均在 final。Python 3.12.10 下运行 application/build_windows_trial.py 新目录 --venv 指向 v0.3.9 的 runtime，再运行 final/pack.py 新目录。A-1.0 锁和登记原图校验通过。final/manifest.json.gz 为完整清单。
- launch.py 检查 VBS、BAT、解压不完整拒绝及重启。restricted.ps1 包目录 脚本名 以 Windows 受限令牌运行 standard、desktop、large、resume。隔离 Python，清空开发环境路径，文档目录不可写时备用位置可用。桌面 1366×768 导入三区 CAD，从零生成 C/A/C，批量调缝、重排、锁定保护、撤销重做，创建迁移副本。另一次解压后 receive.py 打开迁移副本和方案、检查错误链接、验证取消和确认导出，51 块回读通过，35 处分缝告警。两个中文路径均在同一台机器，未在第二台物理电脑验证。
- resume.py 使用 G4-88 五区已有布局，在两区调缝完成后取消、保存重开并续做剩余区。第 1、4 区及四块锁定板未变，跨版本组合、撤销重做及五区双孔 DXF 通过，129 块、51 处分缝告警。large.py 复用 G4-90 南京 25 区中断项目，续做及二次批量编辑、保存重开。verify.py "南京 25 区" 独立核对 26 边界、2384 共享缝、1069 编号与各区围合，653 处原有告警未处理。两者均非全图从零生成。after.py 对两个解压目录操作后分别复核 6016 个清单文件及无 pyc。
- python -m pytest tests/application research/g2_chatgpt/test_layout_recovery.py -k "not fabrication" -q -rs，107 通过、6 子测试、1 跳过、14 排除。二维试用，不作施工放行。未调整评分或门限，P5 取消，性能及 G5 暂停。
2026-12-31T21:48:10.6801817+08:00 Codex · Codex Desktop Windows · G4-91-TRIAL-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · v0.3.10-trial 已公开发布，匿名下载哈希核对成功。构建标签 1ad8b5c。已测普通用户、双目录、连续编辑与中断续做。下一步接收用户实机反馈。 Codex 单写，提交为本条所在提交。
