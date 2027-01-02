# G4-50 参数联动与可移植方案

Codex / Codex Desktop Windows / G4-50-CONTROLS-20261228 / PR #103 / #85 #100。基线 2def8caa3c5b220e191d6273bd7d470defde76b6。优先完整功能，暂停局部调参、性能和 G5。沿用原生成器和全部质量门。

工作台区域管理增加待应用状态、主版面积分布及应用勾选区变化。仅调缝时从原始板面及共享缝重算净轮廓和编号位置，前后复核，保留几何、偏差及原种子。其他生成参数变化交给原引擎重排。未变区域跳过，整批成功才提交。生成勾选区仍可主动重排。不等宽端点相遇时联动另一端，间隔至少 0.01 mm。JSON 方案携带所用原图，加载校验摘要及解码，兼容旧版。多区方案仍绑定原 CAD。

## Windows 实测

从仓库根目录运行本目录脚本，使用项目 Python 环境并将仓库根、src、application、research/g2_chatgpt 以及 G0-LIVE-REGION、G0-FIVE-JUNCTIONS、AB-VISUAL-RESTORE、NSS-NATURAL-SEAM-QUALITY-001 记录目录加入 PYTHONPATH，QT_QPA_PLATFORM=offscreen。南京原图来自 G4-48-NJ。A 原图读取 references/originals/MANIFEST.json 登记文件。

- workflow.py 和 workflow.log 用 G4-49 的南京 25 区项目勾选 3、4、6。第 3 区 50 缝全部 4 mm，第 6 区 49 缝 2.01–5.99 mm，23 区逐项不变。changes.nssproj 保存重开，plan.dxf 回读 1074 块 2394 缝。恢复密拼 restored.nssproj 全量等于原始布局。复用原排板，未全图重新求解。原有 1 区面积未过、654 处偏差仍保留，仅供设计核对。首次试验自动保存覆盖了调缝项目的活动版，已分开保存并复测。
- matrix.py、matrix.log、results.py、results.log 和 compare.py。南京 4 区，1800×1200，请求种子 43。首次直接传递原始 DXF 被旧单位标记拦截，见 raw-input.log，改走工作台 calculation_view。标准 12 块，偏小 14 块，实际种子分别 44、41。偏大 11 块目标五次均失败，保留 large 诊断，未绕过。大板多和穿插均改变分区。三种接缝原板环哈希一致。自定义 A 三档均实际种子 44，12 块，均 3 处偏差且面积未过。compare.png 同尺度实算轮廓，上排标准、面积和分布，下排自定义三档，颜色指面积验收。差异不能证明视觉达标。
- portable.py 由桌面从空项目导出含原图方案，再在南京第 8 区加载。偏大、大板多、穿插、更贴近、等宽 3 mm，16 块，面积通过，最大板旋转包络 1597.2×1196.7 mm，4 处偏差。详见 portable.log 和 runs。
- tests.log 记录 tests/application 下 test_controls_link、test_region_manager、test_ui02、test_paving_controls、test_curved_export、test_cad、test_default_stock_size、test_project、test_import88 共 30 项及 6 个子测试通过。

下一步集中验证跨风格方案对目标面积和实际分布的稳定性，保留失败状态及设计导出提示。Codex 单写至同步，接手先核对 PR 头。不发包。
