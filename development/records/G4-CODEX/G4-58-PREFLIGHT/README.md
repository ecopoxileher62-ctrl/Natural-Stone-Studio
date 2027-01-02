2026-12-28T21:54:04.7419805+08:00 Codex / Codex Desktop Windows / G4-58-PREFLIGHT / PR #103 #85 #100 / codex/g4-visual-1224 / 7a0dee4。双区混合输入生成并迁移成功，26 处偏差保留。修改 application/build_windows_trial.py 解除开发机路径依赖、防止覆盖旧包，__main__.py 允许 Windows 插件自测，.github/workflows/trial-preflight.yml 与 development/records/G4-CODEX/G4-58-PREFLIGHT/check.py 及样本用于异机复测。远端待验，Codex 单写。

## 本机验证及复现

Windows 11，Python 3.12.10，依赖见 requirements.txt。包内解释器隔离，运行时 PATH 限定为 Windows 和 System32，清空 PYTHONPATH。原包用 check.py create 从 G4-54 的真实圆弧小样增加矩形、同层干扰线及图框。图层选择后先断口拦截，再排除干扰线，双区生成后用工作台创建独立迁移副本。保留原始图纸 two.dxf 和两个区域完整布局的规范 JSON SHA-256。初版 26 处偏差。

新目录构建用当前 Python 的 sys.base_prefix，旧目录保护、控制台 BAT 与 VBS 分别实测。启动检查使用 Windows 平台插件，导入并保存重开两区。清单见 manifest.json.gz。没有发布新包。用包内 python/python.exe -B check.py verify 在空目录中仅复制 transfer.nssproj，先比对两区哈希，选择第二区将尺度改为偏小并局部生成，验证第一区所有结果字段不变、第二区确有变化。保存重开后再核对。文件选择和试用导出确认用自动化应答，未模拟生成或回读结果。launcher.py 在仓库根目录加入模块路径后运行，传入包目录。定向回归 60 项及 6 个子测试通过。

本机输出 after.nssproj 和 verified.dxf。读回毫米，71 块 164 条共享缝，240 个实体，两个区域的围合及覆盖误差均为 0 mm²。外轮廓按原件保留三条 LINE 和一段 ARC 组成的闭环与一条矩形 PL，曲线环未转为单条 PL。图层及色号见 layers.log。仍有 24 处未解析分缝，1 区面积分级比例未达标。只作试用设计，未放宽施工质量门。未展开局部修缝、性能优化或 G5。

## 异机实测

[GitHub Actions Windows Server 2022 独立任务](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/52309279389/job/161775482118) 基于 918dbadf03e081ca8dd0514c43ef87490ce2d0f5 重新安装依赖并构建。移动运行目录后打开源机项目，未选第一区与原件哈希完全一致。运行日志节选 windows2022.log。原始异机结果 remote.zip 含 after.nssproj、verified.dxf 和 readback.json，共 326862 字节，SHA-256 f8e1d14d8b1de9495db61c13eebcf887a249992c06bc172fb45397b57b24f374。保留仓库副本，不依赖临时下载地址。

回读报告两机相同。首次对比脚本读取 ZIP 内 CRLF 时内存流错误显示空图，已按通用换行读取。精确比较 240 个实体有 117 个记录不同。compare.py 逐顶点量测，重新生成的第二区采用相同输入与种子 44，最大顶点差 0.00014928633557104122 mm，最大文字插入点差 0.0000800788384367479 mm。拓扑对应顶点数量、凸度、文字编号、图层和颜色一致。未把非零位移当作完全相等，未改精度或任何验收标准。差异来源尚未定位。独立云主机验证不涵盖所有 Windows 客户端或显示硬件。
2026-12-28T21:58:14.1360598+08:00 Codex / Codex Desktop Windows / G4-58-PREFLIGHT-2 / PR #103 #85 #100 / codex/g4-visual-1224 / 918dbad。Windows 11 → Windows Server 2022 独立构建与迁移、局部重生成及 DXF 回读完成。未选区哈希不变。重生成区跨机坐标非逐点一致，最大位移约 0.0001493 mm。24 处分缝偏差和 1 区比例未达标。下一步复核跨平台数值一致性和普通用户桌面安装路径，暂不发布，性能及 G5 暂停。 Codex 单写至同步。
