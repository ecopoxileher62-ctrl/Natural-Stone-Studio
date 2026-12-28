# G4-57 独立环境和混合 CAD

Codex / Codex Desktop Windows / G4-57-TRIAL-20261228 / PR #103 / #85 #100
分支 codex/g4-visual-1224，基线 348656be95a4902da40411fc24d4465cd81e9fb3。时间和改动清单见 development/updates/G4-Codex-20261228-Trial57.json。

任务来自用户要求的试用前流程核查。检查发现原打包脚本运行旧界面自测，VBS 检查直接成功。已改为用包内 Python 和 VBS 调 pythonw 分别启动当前工作台，导入双区域并保存重开。构建校验路径支持单引号。首轮 build.log 的转义警告已修正。final.log、PACKAGE-VERIFICATION.json 和压缩清单对应终检目录，仅用于测试，未发布试用包。

混合 CAD 原先只能按层过滤。同层辅助线可点击排除或按编号输入，再点恢复。预览采样只用于显示及拾取，图块整组处理。每次修改使上次检查失效。保留原件，排除编号随项目保存并参与方案匹配和迁移复核。重叠线请按编号区分，已选层外的编号阻止导入。

用 application/build_windows_trial.py 和匹配锁定依赖的 --venv 构建到空目录。设置 QT_QPA_PLATFORM=offscreen、OPENBLAS_NUM_THREADS=1，清空 PYTHONPATH 和 PYTHONHOME，包内 python/python.exe -B -u 运行本目录 isolated.py。Windows 同机隔离，Python 3.12.10，含中文、空格及单引号路径。仅包内模块路径。G4-56 三份单文件副本分别迁至空目录，多版回退通过。弧线、椭圆、凸度、凹形和岛洞识别通过，断口和自交被拦截。首次截图脚本未加载正式入口的中文字体，已补齐并复跑，见 first.log 和 flow.log。

mixed.dxf 的 #37 干扰线先被定位，点选排除后 12㎡，A，当前注册默认 1500×1000。生成、保存、重开、原件逐字节核对、plan.dxf 回读通过，30 块 70 缝，围合及覆盖误差 0 mm²，保留 7 处偏差警告，不能据此认定施工合格。其余轮廓只复查识别。tests.log 为应用及多外环定向回归。质量门未改。

Codex 单写至同步，后续先核对 PR 头，在另一台干净 Windows 用相同构建打开 mixed.nssproj 并复核显示、启动及导出。暂不发布，性能及 G5 暂停。
