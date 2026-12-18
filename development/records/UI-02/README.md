# UI-02 Windows 0.2.0 试用

Codex Desktop Windows 2026-12-18，#85，接管依据为项目负责人新任务令，工作分支 codex/ui02-01a28436。#84 已合并。WorkBuddy 交接快照 9eab098 报告工作树干净，保留其分支，接管通知已发 #74/#83/#85。

二维设计采用 planar-v1 适配。原 DXF 按实体拆区，每区独立进程调用现有 stone_limit_worker，输入长宽排序、真实面积与单图密度，限制同时传给布局和单块旋转适配。无虚构三维字段，无冻结合同修改。仅支持 0 mm，未支持的尺度偏好、风格强度、非零缝不开放。自定义意向图仅保存原始资产与摘要。旧项目只映射首个 CAD 到工作台，重新保存请指定新位置。

每块以区域、冻结分类、边界归属及实际 owner 序号生成显示编号，最少两位。按绑定的版本输出全部区域，预览开关不参与输出。导出限毫米闭合直边 LWPOLYLINE。回读分缝曲率、几何、填充区域、图层和编号后原子替换。仅二维试用，未做正式施工放行，AutoCAD 实机填充、排样、三维加工及视觉均待验。

在仓库根目录运行 python application/verify_ui02.py <新输出目录>。包内使用 python/python.exe 运行 repo/application/verify_ui02.py。包内双区实际生成见 packaged/，最终补充分缝回读和提示后的已生成几何复验见 final-replay/，A43/ 为双区 76 块样例，test1/ 为 B 44 试算曲率偏差被拦截的证据。回归用 python -m unittest discover -s tests/application -t .，19 项含 1 跳过。初次省略 -t . 导致相对导入失败，已纠正。

构建用 application/build_windows_trial.py，--base-python 和 --venv 分别指向同仓库 v0.1.0-trial-fix83 解压的 python 和 runtime。完整包包含逐文件清单，最终打包按清单核对更新后的源文件。版本 v0.2.0-trial，关联首次加入本记录的提交，附件 Natural-Stone-Studio-0.2.0-trial.zip 233022821 字节，SHA-256 7f0d3a76ed3d814c3427cefa70041c82f21f85fd005d5f7e82d16e5c07ea0697。发布与远端验证见 #85。

树池试验仅接入边界矩阵。在生成前为困在同一极短直边的相邻接点借用相邻空闲段，保留原边界及内部邻接。首次 43 区间断开见 tree43/failure.json。修正覆盖区间后 43/44/45 归档投影通过，完整复验单独记录。未将试验推广到应用。
