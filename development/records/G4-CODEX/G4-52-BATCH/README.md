# G4-52 南京全图组合方案、批量恢复与 DXF 回读

Codex / Codex Desktop Windows / G4-52-BATCH-20261228 / PR #103 / #85 #100。基线 10af8f456c31ef9275f180e23bcc46afc71ae17a。优先完整流程，暂停局部调参、性能和 G5。未修改生成算法与质量门，未发包。

区域管理中将项目单套方案套用到各组勾选区，再统一勾选，点击应用勾选区变化。表头统计重排、调缝及未改。批次开始前随项目存储主版、选区和模式。失败不发布部分结果，同一主版重开区域管理恢复选择，手动重试。成功后清除待办。没有变化时不启动。导出回读按实际写出的缝线重建闭合面，额外校验重建面积并逐区记录。

## 复现与证据

仓库根目录按 G4-50 Python 路径，QT_QPA_PLATFORM=offscreen，运行本目录 run.py 后运行 verify.py。用 G4-49-WORKBENCH/nanjing.nssproj 的南京全图 25 区 1800×1200 既有主版。未重新生成未选区。Qt 文件选择、命名与设计导出提示自动应答。

- 第 3、25 区等宽 4 mm，第 6 区不等宽 2–6 mm，第 8 区切换 C 重排，第 4 区勾选未改。组合参数存入 batch.nssproj 项目方案库。见 combination.png、retry.png。
- 有意用同名文件占据第 8 区工作目录，前两区调缝完成后触发真实文件系统错误。验证无新版本、原 25 区一致、按钮恢复、重开后选择恢复。首次系统报错含长路径，改为显示区域和另存提示后再跑通过。见 initial.log、run.log、runs。重试后 hashes.json 证明未选 20 区加未改 1 区完全相同，另 3 区仅调缝，原板环和缝线保留。
- plan.dxf 与 readback.json。25 区 26 条边界、1 个孔洞、1069 块、2384 条缝，各区围合及覆盖面积差均 0 mm²。故意破坏副本第 25 区一条共享缝后导出被拦，已有文件 SHA-256 不变。原有质量提示保留，1 区面积比例未过，653 处分缝偏差。仅供设计核对，未放行施工。
- verify.py 独立读取落盘 DXF，对照原始 DXF 和项目板环，以项目外壳和落盘缝线重新围合并核对编号。初次严格比较曲线离散采样时，359 号实体出现 3.64e-12 mm 差异，见 initial-verify.log。原件末尾重复起点，计算视图已去重复。改为直接精确比较有效顶点、宽度、凸度与闭合状态，未增加容差。verify.log 全部通过。
- tests.log 记录 tests/application 下 test_preset_library、test_controls_link、test_region_manager、test_ui02、test_paving_controls、test_curved_export、test_cad、test_default_stock_size、test_project、test_import88 共 34 项及 6 子测试通过。

下一步在另一份实际图纸复测多方案跨项目复用与版本回退。Codex 单写至同步，接手先核对 PR 头。
