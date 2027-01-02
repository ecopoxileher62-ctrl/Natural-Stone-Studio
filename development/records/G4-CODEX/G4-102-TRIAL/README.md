2027-01-02T13:35:14.7142811+08:00 Codex · Codex Desktop Windows · G4-102-TRIAL-20270102 · PR #103 #85 #100 codex/g4-visual-1224 · 基线0d98d47f，工作台和使用说明更新为v0.3.11-trial，版本差异已核对。下一步独立包验测，未发布。 Codex 单写，提交为本条所在提交。
# v0.3.11-trial Windows x64 便携试用版

构建提交 61e20d62c1450d61fa22ef5131b3e1a58bc8edc8，包含 G4-101 的导入、组合接缝和导出修复。PR #103，Codex Desktop Windows，G4-102-TRIAL-20270102。G5、提速暂停，未改质量门或逐条修缝。

- [发行页](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/tag/v0.3.11-trial) · [Windows ZIP](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/download/v0.3.11-trial/Natural-Stone-Studio-v0.3.11-trial-win64.zip)
- 216751883 字节，SHA-256 0f4f94dbb9dbb91d1ce8047605be7f27ff52df5eca6cbb216ff9e144fdcae962。完整清单 manifest.json.gz。
- Python 3.12 Windows 在仓库根运行 application/build_windows_trial.py 新目录 --venv 上版 v0.3.10 解压包的 runtime 目录，再运行 pack.py 新目录。冻结锁及原始ABCDE验证通过。两份新解压包位于中文含空格及 & 的目录。首次用带正斜杠路径调用 runas 失败，改用 Resolve-Path 返回的完整 Windows 路径后正常启动。launch.py 校验 VBS、BAT、不完整解压拒绝及完整包重启。PowerShell 直接调用 restricted.ps1 包根绝对路径 用例名，系统 PATH、清空 PYTHONPATH、受限令牌、隔离解释器。全部用例完成后 after.py 两个包根目录，逐件复核各6017文件及无新增 pyc。
- 第一目录 standard 不可写文档目录下备用保存重开；complex 从凹形曲线带孔 CAD 新建 B 13板，种子43、1200×1200，3–8 mm 变宽、密拼、4 mm 等宽，中心线相同，三次 DXF 覆盖围合误差0。desktop 实际 Windows Qt 1366×768 三区 C/A/C 从零排板，调缝、两区重排、未选区不变、锁定拦截、撤销重做、迁移。将 transfer.nssproj 复制成“迁移 & 副本.nssproj”。
- 第二目录 receive 核对三区四版、失效引用拒绝、取消及确认导出，out.dxf 51 板回读通过，仍35处偏差。edit 测原有曲线及双孔样板收口、拆分、重合、预览撤销、保存重开、DXF。曲线修改后覆盖与围合误差均约5.61e-15 mm²，双孔112/111板均0。retune 两个已有编辑样板分别切换三种缝宽，六次回读均0。未对所有轮廓或不同物理机器作保证，未施工放行。
2027-01-02T13:49:29.2477852+08:00 Codex · Codex Desktop Windows · G4-102-TRIAL-20270102 · PR #103 #85 #100 codex/g4-visual-1224 · v0.3.11-trial 已发布。独立包普通用户启动、凹弧带孔三种缝、双孔编辑、项目迁移与DXF回读通过，6017项复核通过。匿名完整下载216751883字节哈希一致，见development/records/G4-CODEX/G4-102-TRIAL。三区35处告警保留。下一步收集实机试用反馈。 Codex 单写，提交为本条所在提交。
