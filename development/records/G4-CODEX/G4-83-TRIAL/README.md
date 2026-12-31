# G4-83 Windows x64 便携版
Codex Desktop Windows · Codex · G4-83-TRIAL-20261231 · 2026-12-31T11:18:15.4597502+08:00 · 基线 10c9c9db39b3f431f2b8d8b51d8c9f76ea669c96，PR #103。

- 应用工作台与使用说明更新版本。初测发现迁移提示将参数预设数量误称为全部方案数量，实际整图方案可打开。已分列整图与参数预设并重建。initial 及 initial-* 为未发布初测。应用回归 92 passed，6 子测试，1 skipped，14 deselected。
- Python 3.12.10，运行 application/build_windows_trial.py 新空目录 --venv 指向 v0.3.8 独立 runtime。依赖 A-1.0 与五张原图通过。pack.py 对构建目录压缩并解压到中文空格 & 路径，launch.py 对解压目录执行两种启动、中断解压拒绝及完整重启，6981 文件哈希复核。包清单 manifest.json.gz。最终 ZIP 225655288 字节，SHA-256 40713e813ebdadcbfb86cb5576fc6159925e9d8533afb2d6baa95a3756df8613。
- restricted.ps1 传入包目录和脚本名，用 Windows runas 0x20000 清空 PYTHONPATH 并隔离 PATH。standard 模拟文档不可写，回退保存重开成功。desktop 实际 Windows Qt 1366×768，非管理员令牌，三区 C/A/C，局部调缝、重新生成、锁定、撤销重做、整图方案迁移。E 盘中文目录独立收件，receive 使用 C 盘另一解压目录和独立工作区，admin 0，三区数据逐项一致、四版本、失效引用拦截、DXF 51 块围合编号通过，仍有 35 条分缝告警。仅同机跨环境验证，无第二台物理机。portable.py 另用包内解释器验证多区编辑、取消、重开、组合及异常退出恢复。未放行施工。P5 取消，性能及 G5 暂停。
- 发布仅用最终 ZIP。下一步核验 GitHub 资产、标签及匿名下载。
