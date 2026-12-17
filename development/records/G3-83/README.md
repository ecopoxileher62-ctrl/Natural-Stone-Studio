# #83 Windows 启动修复
用户实机 800A03F3 已用 cscript 复现，第 2 行说明没有注释。另有 venv 绝对路径、应用导入路径、隐藏主窗和控制台 tee 依赖。改用包内解释器及相对 _pth。WScript 真实启动，Windows IsWindowVisible 由 0 变为 1，Responding=True。双区域运行见 trial.log 与 trial/。
原 v0.1.0-trial 可解压 NSS-0.1.0-trial-fix83.zip 覆盖至启动软件.vbs 所在目录，保留 python 子目录结构。1010 字节 SHA256 3f3a7a2f1807837ff1a3fb26f11c36b25c68c271602e0493f2ad46afb628dc83。
完整包 v0.1.0-trial-fix83，基于 dbe7d67 加本提交，使用原试用包 python 和 runtime 依赖构建。Natural-Stone-Studio-0.1.0-trial-fix83.zip 233008507 字节 SHA256 9ce94ed96cbf843377d8ee7a693f584397db12fa2e85f85b5d3dd3ae3c98932f，远端状态见 #83。
