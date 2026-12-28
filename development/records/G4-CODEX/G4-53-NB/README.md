# G4-53 跨项目复用、历史恢复及宁波联调

Codex / Codex Desktop Windows / G4-53-NB-20261228 / PR #103 / #85 #100。基线 eef6ad152c3db7f0036f8fcb1dd99438c67728b4。按用户指令优先整体功能，未修改生成器、质量门，暂停局部偏差、性能和 G5，未发包。

## 工作台

项目方案库可从另一个 nssproj 选择单套方案、共用设置或分区中的某一套参数，复制必要的自定义原图并核对 SHA-256，同名异参加后缀，重复导入相同方案复用。未切换前不修改参数，不跨图移植区域编号或几何。修复旧方案省略 joint_mm 时预览报错，见 legacy-failure.log。

选择历史版本后点击恢复此版，复制原布局为新主版，与原最新版并排对比，不消耗生成种子。保留所有后续版本，可撤销、重做、保存重开。新生成版本保存共用参数和独立区域作用范围。旧项目无此信息时按实际请求还原，完整版本取第一区参数作为共用值，无法推断原来相同值是否独立。恢复部分版本时不补造未生成区。

## Windows 验证

仓库根目录按 G4-50 Python 路径设置，QT_QPA_PLATFORM=offscreen，按顺序运行 ningbo.py、nanjing.py、verify.py。对话框选项自动输入，真实桌面工作台、实际引擎及导出服务。首次运行记录见两个 initial 日志，补齐独立参数范围后已复跑。

- 宁波原件 G4-44-FIELD/宁波碎拼.dxf，单区无孔，74.087394 ㎡。采用同目录实际 A43 版作为回退基线。导入 G4-51 南京项目自定义 A 并核对原图，再切换 G4-52 南京组合第 3 区等宽 4 mm。用同名文件阻断工作目录模拟 I/O 故障，原版与版本数不变，重开恢复待办，A44 重排成功。切换南京不等宽 2–6，实际 2.02–5.99，原缝线一致。恢复第一版、撤销重做、重开，逐项核对全部布局及下一种子。见 ningbo.log、ningbo.nssproj、restore.png、generated、variable、restored 的 DXF 及 JSON。各 127 块 301 缝，偏差 101、101、112。
- 宁波没有其他独立区域，真正多区保护用 G4-49 南京项目验证。跨项目导入 C 标准，仅重排第 8 区，24 区布局哈希不变，恢复后 25 区全一致。nj-local.dxf、nj-verify.json、nanjing.nssproj。1069 块 2384 缝，保留孔洞，1 区面积未达标，653 处偏差。
- verify.log 独立读取四份 DXF，检查源边界、单位、图层、宽度、落盘分缝与项目外壳重新围合、编号及逐板差异。各区围合面积差均为 0 mm²。全部仅供设计核对，未放行施工。
- tests.log 记录 tests/application 下 test_preset_library、test_controls_link、test_region_manager、test_ui02、test_paving_controls、test_curved_export、test_cad、test_default_stock_size、test_project、test_import88 共 36 项及 6 子测试通过。

下一步优先验证项目另存、异常退出恢复及跨端重新打开。Codex 单写至同步，接手核对 PR 头。
