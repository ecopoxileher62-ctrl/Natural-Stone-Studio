# G4-67 单板编辑与桌面联调

Codex · Codex Desktop Windows · G4-67-EDIT-20261229 · PR #103 · #85 #100 · codex/g4-visual-1224 · 基线 3df5fc6ed1d1bfa3569e9b5036887900757dc02c

用户取消 P5 工程统计。停止评分相关开发。P1 优先，G5 和性能专项暂停。未改生成器、评分、登记意向图或既有质量标准。

[Windows 界面](windows.png) · [试用说明及限制](release.md) · [回归](final-tests.log)

主画布右键选板或开启编辑模式。只处理既有共享弧线，固定端点、外轮廓、锁定板、编号和等级。相关板复核板形、荒料、面积分布、外边界与节点，重算净板，再按版本提交。失败不改主版。锁定区暂不支持保留锁定板同时整区重排。局部换形不改变邻接关系。图库按项目重命名、移除、恢复，保留历史原图。DWG 使用本机 ODA 转换器，临时目录隔离输入，未安装时明确提示。没有安装转换器，只有模拟接口和缺少依赖测试。未覆盖任意照片学习、自由切分合并、所有复杂边界。仍为二维设计，禁止作为施工放行。

## 复现和证据

使用 G4-66-FIELD 的 C 120㎡、1800×1200、种子43 已生成布局和 G4-29-MATRIX/B43.dxf。没有重新生成或评分。执行 check.py 产生尺寸、分缝、换形布局，ui.py 验证版本、锁定、撤销、重做、失败保护和重开。controls.py 使用 Qt 画布真实菜单点击、图库改名移除恢复、3 mm 等宽缝、3 至 6 mm 不等宽缝及密拼。drag.py 拖动 4.91 mm，仅 R1-Sw05 和 R1-Mw126 改动。七份 DXF 回读均144块387缝，围合差0。早期换形失败样本见 check.log，菜单模拟阻塞见 controls2.log，已改真实菜单测试。offscreen 测试环境不显示中文字体，使用 Windows 平台 windows.py 验证 1366×768 工作台。测试为自动化，无真人验收。

Python 3.12.10，python -m pytest -q tests/application -k "not fabrication" -rs。67项和6子项通过，1个实际生成实验跳过，14项加工相关排除。application/build_windows_trial.py 新目录 --venv 指向 G4-59 已校验解压包的 runtime，pack.py 对同一目录压缩及校验，launch.py 对新解压副本测试 VBS、BAT 和残缺目录。zip-*.log 为清空 PYTHONPATH 后解压包自带解释器运行的结果。版本 v0.3.6-trial，233573400 字节，SHA-256 4fbb3e7d81b02a2bf58d2acba20d05bc23ecb077fa341b7b7accdcd3c12301e6。远端状态以发布复核为准。

2026-12-29T17:09:09.4076295+08:00 Codex · Codex Desktop Windows · G4-67-EDIT-20261229 · PR #103 #85 #100 codex/g4-visual-1224 [v0.3.6-trial](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/download/v0.3.6-trial/Natural-Stone-Studio-v0.3.6-trial-win64.zip) 已发布，源提交 4b54174b6933d3c22a6b8f4f1bfa9a4543120840 ，233573400 字节，SHA-256 4fbb3e7d81b02a2bf58d2acba20d05bc23ecb077fa341b7b7accdcd3c12301e6，匿名下载复核通过。锁定板保护、改形、只调缝、重开与DXF见 [记录](README.md)。下一步在具备 ODA 的环境实测 DWG，进一步验证带孔洞区域编辑与锁定区局部重排。G5、性能及评分暂停，P5取消。Codex 单写，已同步检查点。
